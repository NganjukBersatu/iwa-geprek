"""The one rule of a discount typed at the till: its kinds, its purposes, and what it takes off."""
from dataclasses import dataclass
from decimal import Decimal

from app.core.errors import DomainError
from app.core.money import round_rupiah
from app.models.order import Order
from app.models.user import User

PERMISSION = "order.diskon"
TYPE_PERCENT = "percent"
TYPE_AMOUNT = "amount"
PERCENT = Decimal(100)
MAX_NOTE_LENGTH = 255
PURPOSES = {
    "compliment": "Compliment",
    "marketing": "Marketing",
    "staff_meal": "Makan karyawan",
    "other": "Lainnya",
}

FORBIDDEN = "Anda tidak memiliki izin memberi diskon manual."
WITH_PROMO = "Diskon manual tidak bisa digabung dengan promo. Pilih salah satu."
UNKNOWN_PURPOSE = "Pilih tujuan diskon."
NOTE_REQUIRED = "Catatan diskon wajib diisi."
BAD_PERCENT = "Potongan persen harus antara 1 dan 100."
BAD_AMOUNT = "Potongan rupiah harus bilangan bulat lebih dari 0."


@dataclass(frozen=True)
class ManualDiscount:
    type: str
    value: Decimal
    purpose: str
    note: str


def checked(user: User, chosen: ManualDiscount, promo_id: str | None) -> ManualDiscount:
    if not user.allows(PERMISSION):
        raise DomainError(FORBIDDEN, status=403)
    if promo_id:
        raise DomainError(WITH_PROMO)
    if chosen.purpose not in PURPOSES:
        raise DomainError(UNKNOWN_PURPOSE)
    note = chosen.note.strip()
    if not note:
        raise DomainError(NOTE_REQUIRED)
    whole = chosen.value == chosen.value.to_integral_value()
    if chosen.type == TYPE_PERCENT and not (whole and 1 <= chosen.value <= PERCENT):
        raise DomainError(BAD_PERCENT)
    if chosen.type == TYPE_AMOUNT and not (whole and chosen.value > 0):
        raise DomainError(BAD_AMOUNT)
    return ManualDiscount(chosen.type, chosen.value, chosen.purpose, note[:MAX_NOTE_LENGTH])


def amount_of(kind: str, value: Decimal, subtotal: Decimal) -> Decimal:
    if kind == TYPE_PERCENT:
        return round_rupiah(subtotal * value / PERCENT)
    return min(value, subtotal)


def keep(order: Order, chosen: ManualDiscount | None) -> None:
    """Writes the choice on the order, or clears it; the amount itself goes to `order.discount`."""
    order.discount_type = chosen.type if chosen else None
    order.discount_value = chosen.value if chosen else None
    order.discount_purpose = chosen.purpose if chosen else None
    order.discount_note = chosen.note if chosen else None
