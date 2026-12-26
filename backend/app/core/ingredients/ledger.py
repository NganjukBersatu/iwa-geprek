"""The one door for writing an ingredient's stock movements: the web admin and the tablet both come through here.

Stock moves by quantity only; the price and supplier on a receipt are a note of the purchase, and the money is recorded once on the expense screen.
"""
import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import ColumnElement, and_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import clock, uploads
from app.core.errors import DomainError
from app.core.ingredients import messages, pricing
from app.core.ingredients.causes import DAILY_USE_CAUSE, BY_CODE, OTHER, USAGE_BY_CODE
from app.models.ingredient import INGREDIENT_ADJUSTMENT, INGREDIENT_IN, INGREDIENT_OUT, INGREDIENT_RND, INGREDIENT_WASTE, INITIAL_STOCK_CAUSE, RECORD_FIX_CAUSE, RECOUNT_CAUSE, Ingredient, IngredientCard
from app.models.user import User

NOT_FOUND = 404
CONFLICT = 409
PURCHASE_FIELDS = ("supplier_name", "unit_price", "purchase_date")


def tidy(text: str | None) -> str | None:
    cleaned = (text or "").strip()
    return cleaned or None


def own_ingredient(db: Session, outlet_id: str, ingredient_id: str) -> Ingredient:
    """An ingredient of another branch answers as missing, so its existence is not revealed."""
    row = db.get(Ingredient, ingredient_id)
    if row is None or row.outlet_id != outlet_id:
        raise DomainError(messages.INGREDIENT_NOT_FOUND, status=NOT_FOUND)
    return row


def _write(
    db: Session,
    user: User,
    outlet_id: str,
    ingredient_id: str,
    kind: str,
    qty: Decimal,
    note: str | None,
    cause: str | None = None,
    client_id: str | None = None,
) -> IngredientCard:
    ingredient = own_ingredient(db, outlet_id, ingredient_id)
    card = IngredientCard(
        id=str(uuid.uuid4()),
        outlet_id=outlet_id,
        ingredient_id=ingredient.id,
        ingredient_name=ingredient.name,
        kind=kind,
        qty=qty,
        cause=cause,
        user_id=user.id,
        note=tidy(note),
        client_id=client_id,
        # Harga dibekukan saat dicatat, supaya nilai catatan tidak ikut berubah saat harga beli berganti.
        unit_price=pricing.card_price(ingredient),
    )
    db.add(card)
    try:
        db.commit()
    except IntegrityError:
        # Dua kiriman berkunci sama bersamaan: yang kalah mengembalikan kartu milik yang menang.
        db.rollback()
        found = _by_key(db, outlet_id, client_id)
        if found is None:
            raise
        return found
    return card


def _by_key(db: Session, outlet_id: str, client_id: str | None) -> IngredientCard | None:
    if not client_id:
        return None
    return db.scalar(select(IngredientCard).where(IngredientCard.outlet_id == outlet_id, IngredientCard.client_id == client_id))


def _supplier(name: str | None) -> str | None:
    return " ".join((name or "").split()) or None


def _purchase_day(day: date | None) -> date | None:
    if day is not None and day > clock.today():
        raise DomainError(messages.PURCHASE_DATE_AHEAD)
    return day


@dataclass(frozen=True)
class Purchase:
    qty: Decimal
    supplier_name: str | None = None
    unit_price: Decimal | None = None
    purchase_date: date | None = None


def receive_lines(db: Session, user: User, outlet_id: str, ingredient_id: str, lines: list[Purchase], note: str | None) -> list[IngredientCard]:
    """Satu kartu per supplier, disimpan sekaligus bersama harga rata-rata bahan yang baru."""
    ingredient = pricing.locked(db, own_ingredient(db, outlet_id, ingredient_id).id)
    cards = [
        IngredientCard(
            id=str(uuid.uuid4()),
            outlet_id=outlet_id,
            ingredient_id=ingredient.id,
            ingredient_name=ingredient.name,
            kind=INGREDIENT_IN,
            qty=line.qty,
            user_id=user.id,
            note=tidy(note),
            supplier_name=_supplier(line.supplier_name),
            unit_price=line.unit_price,
            purchase_date=_purchase_day(line.purchase_date) or clock.today(),
            price_averaged=line.unit_price is not None,
        )
        for line in lines
    ]
    pricing.add_purchase(ingredient, [(line.qty, line.unit_price) for line in lines if line.unit_price is not None])
    db.add_all(cards)
    db.commit()
    return cards


def receive(
    db: Session,
    user: User,
    outlet_id: str,
    ingredient_id: str,
    qty: Decimal,
    note: str | None,
    supplier_name: str | None = None,
    unit_price: Decimal | None = None,
    purchase_date: date | None = None,
) -> IngredientCard:
    return receive_lines(db, user, outlet_id, ingredient_id, [Purchase(qty, supplier_name, unit_price, purchase_date)], note)[0]


def waste(db: Session, user: User, outlet_id: str, ingredient_id: str, qty: Decimal, cause: str, note: str | None) -> IngredientCard:
    if cause not in BY_CODE:
        raise DomainError(messages.CAUSE_UNKNOWN)
    if cause == OTHER and not tidy(note):
        raise DomainError(messages.OTHER_NEEDS_NOTE)
    return _write(db, user, outlet_id, ingredient_id, INGREDIENT_WASTE, -qty, note, cause)


def daily_use_state(db: Session, outlet_id: str, ingredient_id: str) -> tuple[IngredientCard | None, IngredientCard | None]:
    """Isian harian terakhir sebelum hari ini (sumber sisa kemarin) dan isian hari ini."""
    today = clock.today()
    mine = select(IngredientCard).where(IngredientCard.outlet_id == outlet_id, IngredientCard.ingredient_id == ingredient_id, IngredientCard.usage_date.is_not(None))
    before = db.scalar(mine.where(IngredientCard.usage_date < today).order_by(IngredientCard.usage_date.desc()).limit(1))
    return before, db.scalar(mine.where(IngredientCard.usage_date == today))


def daily_use(db: Session, user: User, outlet_id: str, ingredient_id: str, opened: Decimal, remaining: Decimal, previous: Decimal | None, note: str | None) -> IngredientCard:
    """Terpakai = sisa kemarin + dibuka hari ini - sisa hari ini; isian ulang di hari yang sama menimpa."""
    # Baris bahan dikunci supaya dua perangkat tidak membuat dua isian untuk hari yang sama.
    ingredient = pricing.locked(db, own_ingredient(db, outlet_id, ingredient_id).id)
    if not ingredient.is_indirect:
        raise DomainError(messages.NOT_INDIRECT, code="INGREDIENT_NOT_INDIRECT")
    before, card = daily_use_state(db, outlet_id, ingredient.id)
    # Sisa kemarin hanya boleh diketik saat belum pernah ada isian sebelumnya.
    carried = before.remaining_qty if before is not None else previous or Decimal(0)
    used = carried + opened - remaining
    if used < 0:
        raise DomainError(messages.LEFT_ABOVE_AVAILABLE, code="REMAINING_ABOVE_AVAILABLE")
    if card is None:
        card = IngredientCard(
            id=str(uuid.uuid4()),
            outlet_id=outlet_id,
            ingredient_id=ingredient.id,
            ingredient_name=ingredient.name,
            kind=INGREDIENT_OUT,
            cause=DAILY_USE_CAUSE,
            usage_date=clock.today(),
        )
        db.add(card)
    card.qty = -used
    # Harga dibekukan saat dicatat, supaya nilai pemakaian tidak ikut berubah saat harga beli berganti.
    card.unit_price = pricing.card_price(ingredient)
    card.opened_qty = opened
    card.remaining_qty = remaining
    card.user_id = user.id
    card.note = tidy(note)
    db.commit()
    return card


def trial(db: Session, user: User, outlet_id: str, ingredient_id: str, qty: Decimal, note: str) -> IngredientCard:
    return _write(db, user, outlet_id, ingredient_id, INGREDIENT_RND, -qty, note)


def adjust(db: Session, user: User, outlet_id: str, ingredient_id: str, qty: Decimal, note: str) -> IngredientCard:
    if qty == 0:
        raise DomainError(messages.ZERO_ADJUSTMENT)
    return _write(db, user, outlet_id, ingredient_id, INGREDIENT_ADJUSTMENT, qty, note, RECOUNT_CAUSE)


def recount(db: Session, user: User, ingredient: Ingredient, counted: Decimal, note: str, record_fix: bool = False, fixes_last_change: bool = False) -> IngredientCard | None:
    """Kartu yang menyamakan stok dengan jumlah fisik, disimpan pemanggil; selisih dibaca di bawah kunci baris supaya penjualan yang masuk bersamaan tidak tertimpa, dan None bila tidak ada selisih."""
    balance = db.scalar(select(Ingredient.balance).where(Ingredient.id == ingredient.id).with_for_update())
    difference = counted - (balance or Decimal(0))
    if difference == 0:
        return None
    price = pricing.card_price(ingredient)
    cause = RECORD_FIX_CAUSE if record_fix else RECOUNT_CAUSE
    if fixes_last_change:
        # Pembalik mewarisi sebab dan harga beku Ubah stok terakhir, dibebankan atau tidak, supaya keduanya saling menutup.
        mistaken = db.scalar(
            select(IngredientCard)
            .where(IngredientCard.ingredient_id == ingredient.id, IngredientCard.cause.in_((RECOUNT_CAUSE, RECORD_FIX_CAUSE)), IngredientCard.count_id.is_(None))
            .order_by(IngredientCard.created_at.desc(), IngredientCard.id.desc())
            .limit(1)
        )
        if mistaken is None:
            raise DomainError(messages.NO_RECOUNT_TO_FIX, field="fixes_last_change")
        cause, price = mistaken.cause, mistaken.unit_price
    return IngredientCard(
        id=str(uuid.uuid4()),
        outlet_id=ingredient.outlet_id,
        ingredient_id=ingredient.id,
        ingredient_name=ingredient.name,
        kind=INGREDIENT_ADJUSTMENT,
        qty=difference,
        cause=cause,
        unit_price=price,
        user_id=user.id,
        note=tidy(note),
    )


def initial_stock(user: User, ingredient: Ingredient, qty: Decimal) -> IngredientCard:
    """Kartu stok awal bahan baru, disimpan pemanggil dalam transaksi yang sama dengan bahannya."""
    return IngredientCard(
        id=str(uuid.uuid4()),
        outlet_id=ingredient.outlet_id,
        ingredient_id=ingredient.id,
        ingredient_name=ingredient.name,
        kind=INGREDIENT_ADJUSTMENT,
        qty=qty,
        cause=INITIAL_STOCK_CAUSE,
        user_id=user.id,
    )


def own_card(db: Session, outlet_id: str | None, card_id: str) -> IngredientCard:
    """A card of another branch answers as missing; no branch given means the caller already limits branches itself."""
    card = db.get(IngredientCard, card_id)
    if card is None or (outlet_id is not None and card.outlet_id != outlet_id):
        raise DomainError(messages.MOVEMENT_NOT_FOUND, status=NOT_FOUND)
    return card


def _reprice(db: Session, card: IngredientCard, values: dict) -> None:
    """Dijalankan sebelum kartu diubah, karena hitungannya memakai jumlah dan harga lama."""
    if card.kind != INGREDIENT_IN or not card.ingredient_id:
        return
    old_qty = abs(card.qty)
    new_qty = old_qty if values.get("qty") is None else abs(values["qty"])
    new_price = values["unit_price"] if "unit_price" in values else card.unit_price
    price_changed = "unit_price" in values and values["unit_price"] != card.unit_price
    if not price_changed and not (card.price_averaged and new_qty != old_qty):
        return
    ingredient = pricing.locked(db, card.ingredient_id)
    if ingredient is None:
        return
    pricing.reprice(ingredient, old_qty, card.unit_price if card.price_averaged else None, new_qty, new_price)
    card.price_averaged = new_price is not None


def correct(db: Session, outlet_id: str | None, card_id: str, values: dict) -> IngredientCard:
    """Changes the size, note, or purchase details of one card; a sale's card is left alone, and the direction of a card never flips."""
    card = own_card(db, outlet_id, card_id)
    if card.order_id:
        raise DomainError(messages.FROM_SALE_EDIT)
    if card.usage_date is not None and values.get("qty") is not None:
        raise DomainError(messages.DAILY_USE_BY_FORM, status=CONFLICT, code="DAILY_USE_BY_FORM")
    _reprice(db, card, values)
    if values.get("qty") is not None:
        size = abs(values["qty"])
        if size == 0:
            raise DomainError(messages.ZERO_QUANTITY)
        # An adjustment may go either way; every other kind keeps its own direction.
        card.qty = values["qty"] if card.kind == INGREDIENT_ADJUSTMENT else (size if card.kind == INGREDIENT_IN else -size)
    if "note" in values:
        card.note = tidy(values["note"])
    if any(field in values for field in PURCHASE_FIELDS):
        if card.kind != INGREDIENT_IN:
            raise DomainError(messages.PURCHASE_ONLY_ON_RECEIPT)
        if "supplier_name" in values:
            card.supplier_name = _supplier(values["supplier_name"])
        if "unit_price" in values:
            card.unit_price = values["unit_price"]
        if "purchase_date" in values:
            card.purchase_date = _purchase_day(values["purchase_date"])
    db.commit()
    return card


def remove(db: Session, outlet_id: str | None, card_id: str) -> None:
    """Only the stock row goes; an expense an old purchase once created stays on the expense screen."""
    card = own_card(db, outlet_id, card_id)
    if card.order_id:
        raise DomainError(messages.FROM_SALE_DELETE)
    if card.count_id:
        raise DomainError(messages.FROM_COUNT_DELETE)
    if card.usage_date is not None:
        later = select(IngredientCard.id).where(IngredientCard.ingredient_id == card.ingredient_id, IngredientCard.usage_date > card.usage_date).limit(1)
        if db.scalar(later) is not None:
            raise DomainError(messages.DAILY_USE_HAS_LATER, status=CONFLICT, code="DAILY_USE_HAS_LATER")
    proof = card.proof_path
    if card.price_averaged and card.ingredient_id:
        ingredient = pricing.locked(db, card.ingredient_id)
        if ingredient is not None:
            pricing.reprice(ingredient, abs(card.qty), card.unit_price, Decimal(0), None)
    db.delete(card)
    db.commit()
    uploads.discard(db, proof)


PROOF_FOLDER = "bahan-bukti"
PROOF_RULE = uploads.UploadRule(
    kinds=frozenset({uploads.KIND_PHOTO}),
    unreadable_note="Foto ulang buktinya.",
    not_saved="Foto bukti gagal disimpan. Coba lagi.",
)


def set_proof(db: Session, outlet_id: str | None, card_id: str, image: uploads.UploadedFile) -> IngredientCard:
    """Foto nota atau bukti satu catatan; foto lama dibuang setelah yang baru tersimpan."""
    card = own_card(db, outlet_id, card_id)
    path = f"{PROOF_FOLDER}/{card.id}/{uuid.uuid4()}{image.extension}"
    uploads.store(db, path, image, PROOF_RULE)
    previous = card.proof_path
    card.proof_path = path
    db.commit()
    uploads.discard(db, previous)
    return card


def manual_use_clause() -> ColumnElement[bool]:
    """Satu-satunya definisi pemakaian manual: kartu keluar tanpa pesanan dengan sebab pemakaian."""
    return and_(IngredientCard.kind == INGREDIENT_OUT, IngredientCard.order_id.is_(None), IngredientCard.cause.in_(tuple(USAGE_BY_CODE)))


def use(db: Session, user: User, outlet_id: str, ingredient_id: str, qty: Decimal, cause: str, note: str | None, client_id: str | None) -> IngredientCard:
    """Pemakaian harian bahan tidak langsung; kiriman ulang berkunci sama mengembalikan kartu pertama."""
    if cause not in USAGE_BY_CODE:
        raise DomainError(messages.CAUSE_UNKNOWN)
    if cause == OTHER and not tidy(note):
        raise DomainError(messages.OTHER_NEEDS_NOTE)
    ingredient = own_ingredient(db, outlet_id, ingredient_id)
    if not ingredient.is_indirect:
        raise DomainError(messages.NOT_INDIRECT, code="INGREDIENT_NOT_INDIRECT")
    found = _by_key(db, outlet_id, client_id)
    if found is not None:
        if found.ingredient_id != ingredient.id:
            raise DomainError(messages.KEY_OF_OTHER_INGREDIENT, status=CONFLICT, code="IDEMPOTENCY_KEY_REUSED")
        return found
    return _write(db, user, outlet_id, ingredient.id, INGREDIENT_OUT, -qty, note, cause, client_id)
