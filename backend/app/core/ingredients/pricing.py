"""Harga bahan mengikuti rata-rata tertimbang pembelian; HPP penjualan lama sudah dibekukan di item pesanannya."""
from decimal import ROUND_HALF_EVEN, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ingredient import Ingredient, IngredientCard

# Skala kolom ingredients.unit_price, numeric(14,4).
PRICE_STEP = Decimal("0.0001")


def locked(db: Session, ingredient_id: str) -> Ingredient | None:
    """Baris bahan dikunci supaya dua penerimaan bersamaan tidak saling menimpa rata-rata."""
    return db.scalar(select(Ingredient).where(Ingredient.id == ingredient_id).with_for_update().execution_options(populate_existing=True))


def add_purchase(ingredient: Ingredient, lines: list[tuple[Decimal, Decimal]]) -> None:
    """Barang baru (jumlah, harga) digabung dengan sisa stok; sisa minus atau tanpa harga tidak ikut menimbang."""
    stock = max(ingredient.balance, Decimal(0)) if ingredient.unit_price > 0 else Decimal(0)
    qty = stock + sum((amount for amount, _ in lines), Decimal(0))
    value = stock * ingredient.unit_price + sum((amount * price for amount, price in lines), Decimal(0))
    if lines and qty > 0 and value > 0:
        ingredient.unit_price = (value / qty).quantize(PRICE_STEP)


def reprice(ingredient: Ingredient, old_qty: Decimal, old_price: Decimal | None, new_qty: Decimal, new_price: Decimal | None) -> None:
    """Menghitung ulang rata-rata saat satu kartu diubah atau dihapus; dibiarkan bila stoknya sudah terpakai."""
    average = ingredient.unit_price
    others = ingredient.balance - old_qty
    if others < 0:
        return
    rest = average
    if old_price is not None and others > 0:
        rest = (ingredient.balance * average - old_qty * old_price) / others
    qty = others + new_qty
    value = others * rest + new_qty * (average if new_price is None else new_price)
    if rest >= 0 and qty > 0 and value > 0:
        ingredient.unit_price = (value / qty).quantize(PRICE_STEP)


CARD_PRICE_STEP = Decimal("0.01")


def card_price(ingredient: Ingredient) -> Decimal | None:
    """Harga satuan yang dibekukan pada catatan keluar; bahan yang belum berharga dibiarkan kosong supaya tidak beku di nol."""
    return ingredient.unit_price.quantize(CARD_PRICE_STEP, rounding=ROUND_HALF_EVEN) or None


def card_value(card: IngredientCard, current_price: Decimal | None) -> tuple[Decimal | None, bool]:
    """Nilai rupiah satu kartu; catatan keluar lama tanpa harga dinilai dengan harga rata-rata sekarang dan ditandai perkiraan."""
    if card.unit_price is not None:
        return (abs(card.qty) * card.unit_price).quantize(CARD_PRICE_STEP, rounding=ROUND_HALF_EVEN), False
    if card.qty >= 0 or current_price is None:
        return None, False
    return (abs(card.qty) * current_price).quantize(CARD_PRICE_STEP, rounding=ROUND_HALF_EVEN), True
