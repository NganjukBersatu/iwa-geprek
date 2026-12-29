"""Mengganti satuan bahan: semua jumlah dan harga bahan itu ikut dikonversi, sehingga nilai persediaannya tetap."""
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.core.ingredients import messages
from app.core.ingredients.pricing import PRICE_STEP
from app.core.ingredients.units import QUANTITY_LIMIT, QUANTITY_STEP
from app.models.category import Unit
from app.models.extra import ExtraRecipe
from app.models.ingredient import Ingredient, IngredientCard, IngredientCountChange, IngredientCountDraft, IngredientCountLine, RecipeIngredient
from app.models.variant import VariantChoiceRecipe

# Satu perintah UPDATE paling banyak sebanyak ini, supaya tiap perintah tetap di bawah batas waktu query.
CARD_BATCH = 1000
# Batas putaran: 10 juta catatan per bahan, jauh di atas pemakaian wajar puluhan tahun.
MAX_BATCHES = 10_000
RECIPE_TABLES = (RecipeIngredient, VariantChoiceRecipe, ExtraRecipe)


@dataclass(frozen=True)
class Ratio:
    """`old_amount` satuan lama sama dengan `new_amount` satuan baru, misalnya 72 gram = 1 pcs."""

    old_amount: Decimal
    new_amount: Decimal

    def quantity(self, value: Decimal) -> Decimal:
        return (value * self.new_amount / self.old_amount).quantize(QUANTITY_STEP, rounding=ROUND_HALF_EVEN)

    def price(self, value: Decimal, step: Decimal) -> Decimal:
        return (value * self.old_amount / self.new_amount).quantize(step, rounding=ROUND_HALF_EVEN)


def ratio_between(db: Session, old_unit_id: str | None, new_unit_id: str, typed: Ratio | None) -> Ratio:
    """Satuan sejenis (gram dan kg) dikonversi otomatis; satuan beda jenis (gram dan pcs) memakai perbandingan yang diisi admin."""
    units = {row.id: row for row in db.scalars(select(Unit).where(Unit.id.in_([old_unit_id or "", new_unit_id]))).all()}
    old, new = units.get(old_unit_id or ""), units.get(new_unit_id)
    if new is None:
        raise DomainError(messages.UNIT_NOT_FOUND, field="unit_id")
    same_kind = old is not None and old.dimension is not None and old.dimension == new.dimension and old.base_factor and new.base_factor
    if same_kind:
        return Ratio(old_amount=new.base_factor, new_amount=old.base_factor)
    if typed is None:
        raise DomainError(messages.UNIT_RATIO_REQUIRED.format(source=old.name if old else messages.NO_UNIT, target=new.name), field="unit_old_amount", code="UNIT_RATIO_REQUIRED")
    return typed


def convert(db: Session, ingredient: Ingredient, new_unit_id: str, ratio: Ratio) -> None:
    """Dipanggil dengan baris bahan terkunci; pemanggil yang melakukan commit, jadi gagal di tengah membatalkan semuanya."""
    _convert_recipes(db, ingredient, ratio)
    _convert_cards(db, ingredient.id, ratio)
    _convert_counts(db, ingredient.id, new_unit_id, ratio)
    db.flush()
    # Saldo ikut berubah lewat trigger kartu, jadi barisnya dibaca ulang sebelum harga dan batasnya dikonversi.
    db.refresh(ingredient)
    ingredient.unit_id = new_unit_id
    ingredient.unit_price = ratio.price(ingredient.unit_price, PRICE_STEP)
    ingredient.minimum = ratio.quantity(ingredient.minimum)
    package_size = ratio.quantity(ingredient.package_size)
    if abs(package_size) >= QUANTITY_LIMIT:
        raise DomainError(messages.UNIT_RATIO_TOO_LARGE, field="unit_new_amount")
    # Isi kemasan yang menjadi nol tidak bermakna; kemasannya dibiarkan untuk diisi ulang admin.
    if package_size > 0:
        ingredient.package_size = package_size


def _convert_recipes(db: Session, ingredient: Ingredient, ratio: Ratio) -> None:
    """Takaran resep menentukan HPP dan stok, jadi takaran yang hilang karena pembulatan ditolak, bukan dibulatkan ke nol."""
    for table in RECIPE_TABLES:
        for recipe_id, qty in db.execute(select(table.id, table.qty).where(table.ingredient_id == ingredient.id)).all():
            converted = ratio.quantity(qty)
            if qty != 0 and converted == 0:
                raise DomainError(messages.UNIT_RATIO_TOO_COARSE.format(name=ingredient.name), field="unit_new_amount", code="UNIT_RATIO_TOO_COARSE")
            db.execute(update(table).where(table.id == recipe_id).values(qty=converted))


def _convert_cards(db: Session, ingredient_id: str, ratio: Ratio) -> None:
    quantity = func.round(IngredientCard.qty * ratio.new_amount / ratio.old_amount, 3)
    if db.scalar(select(func.max(func.abs(IngredientCard.qty))).where(IngredientCard.ingredient_id == ingredient_id)) is not None:
        largest = db.scalar(select(func.max(func.abs(quantity))).where(IngredientCard.ingredient_id == ingredient_id))
        if largest >= QUANTITY_LIMIT:
            raise DomainError(messages.UNIT_RATIO_TOO_LARGE, field="unit_new_amount")
    last_id = ""
    for _ in range(MAX_BATCHES):
        batch = db.scalars(
            select(IngredientCard.id).where(IngredientCard.ingredient_id == ingredient_id, IngredientCard.id > last_id).order_by(IngredientCard.id).limit(CARD_BATCH)
        ).all()
        if not batch:
            return
        db.execute(
            update(IngredientCard)
            .where(IngredientCard.id.in_(batch))
            .values(
                qty=quantity,
                unit_price=func.round(IngredientCard.unit_price * ratio.old_amount / ratio.new_amount, 2),
                opened_qty=func.round(IngredientCard.opened_qty * ratio.new_amount / ratio.old_amount, 3),
                remaining_qty=func.round(IngredientCard.remaining_qty * ratio.new_amount / ratio.old_amount, 3),
            )
            .execution_options(synchronize_session=False)
        )
        last_id = batch[-1]
    raise DomainError(messages.UNIT_HISTORY_TOO_LONG, code="UNIT_HISTORY_TOO_LONG")


def _convert_counts(db: Session, ingredient_id: str, new_unit_id: str, ratio: Ratio) -> None:
    """Opname lama, draf, dan jejak perubahannya ikut dikonversi supaya laporan stok tidak mencampur dua satuan."""

    # Dikali lalu dibagi dengan dua angka perbandingan apa adanya; hasil bagi yang dihitung lebih dulu ikut terpotong skala kolomnya.
    def scaled(column):
        return func.round(column * ratio.new_amount / ratio.old_amount, 3)

    db.execute(
        update(IngredientCountLine)
        .where(IngredientCountLine.ingredient_id == ingredient_id)
        .values(
            unit_id=new_unit_id,
            book_balance=scaled(IngredientCountLine.book_balance),
            counted=scaled(IngredientCountLine.counted),
            value=func.round(IngredientCountLine.value * ratio.old_amount / ratio.new_amount, 4),
        )
        .execution_options(synchronize_session=False)
    )
    db.execute(update(IngredientCountDraft).where(IngredientCountDraft.ingredient_id == ingredient_id).values(counted=scaled(IngredientCountDraft.counted)).execution_options(synchronize_session=False))
    db.execute(
        update(IngredientCountChange)
        .where(IngredientCountChange.ingredient_id == ingredient_id)
        .values(old_counted=scaled(IngredientCountChange.old_counted), new_counted=scaled(IngredientCountChange.new_counted))
        .execution_options(synchronize_session=False)
    )
