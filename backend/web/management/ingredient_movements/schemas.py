from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from web.management.ingredient_movements import constants as c

# "use" adalah pemakaian manual bahan tidak langsung: kartu keluar tanpa pesanan.
Kind = Literal["masuk", "keluar", "rusak", "rnd", "penyesuaian", "use"]

# Nama supplier wajib dan tidak boleh hanya spasi.
SupplierName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=c.MAX_SUPPLIER_LENGTH)]


class SupplierTotalOut(BaseModel):
    supplier_name: str
    receipt_count: int
    total: Decimal = Field(description="Quantity times purchase price of the receipts in the range; a receipt without a price adds nothing")
    last_business_day: date


class ReceiptIn(BaseModel):
    """Ingredients that arrived: the stock goes up and the purchase is noted; money is recorded on the expense screen."""

    ingredient_id: str
    qty: Decimal = Field(gt=0, description="In the unit of the ingredient, e.g. 800 for 800 g")
    note: str | None = Field(None, max_length=c.MAX_NOTE_LENGTH)
    supplier_name: SupplierName
    unit_price: Decimal | None = Field(None, ge=0, max_digits=c.PRICE_DIGITS, decimal_places=c.PRICE_DECIMALS)
    purchase_date: date | None = Field(None, description="Left out, it is today")


class PurchaseLineIn(BaseModel):
    qty: Decimal = Field(gt=0)
    supplier_name: SupplierName
    unit_price: Decimal | None = Field(None, ge=0, max_digits=c.PRICE_DIGITS, decimal_places=c.PRICE_DECIMALS)
    purchase_date: date | None = Field(None, description="Left out, it is today")


class ReceiptLinesIn(BaseModel):
    """One ingredient bought from one or more suppliers; saved together or not at all."""

    ingredient_id: str
    note: str | None = Field(None, max_length=c.MAX_NOTE_LENGTH)
    lines: list[PurchaseLineIn] = Field(min_length=1, max_length=c.MAX_PURCHASE_LINES)


class WasteIn(BaseModel):
    """Ingredient thrown away; the quantity is positive and the server stores it as a decrease."""

    ingredient_id: str
    qty: Decimal = Field(gt=0)
    cause: str = Field(min_length=1, max_length=30, description="A code from the causes list; without it, natural shrinkage cannot be told from carelessness")
    note: str | None = Field(None, max_length=c.MAX_NOTE_LENGTH)


class UseIn(BaseModel):
    """Daily use of an indirect ingredient; the quantity is positive and the server stores it as a decrease."""

    ingredient_id: str
    qty: Decimal = Field(gt=0)
    cause: str = Field(min_length=1, max_length=30, description="A code from the usage causes list")
    note: str | None = Field(None, max_length=c.MAX_NOTE_LENGTH)
    client_id: str | None = Field(None, min_length=8, max_length=64, description="Random key; a resend with the same key returns the first card")


class DailyUseIn(BaseModel):
    """Today's count of an indirect ingredient; the server works out what was used."""

    ingredient_id: str
    opened: Decimal = Field(ge=0, max_digits=16, decimal_places=3)
    remaining: Decimal = Field(ge=0, max_digits=16, decimal_places=3)
    previous: Decimal | None = Field(None, ge=0, max_digits=16, decimal_places=3, description="Read only when the ingredient has no earlier daily entry")
    note: str | None = Field(None, max_length=c.MAX_NOTE_LENGTH)


class DailyUseStateOut(BaseModel):
    previous: Decimal | None = Field(description="What was left at the last earlier entry; empty when there is none")
    opened: Decimal | None = Field(description="Today's entry, when there is one")
    remaining: Decimal | None
    note: str | None


class TrialIn(BaseModel):
    """Ingredient used to try a new menu: it leaves, but it is neither a sale nor waste."""

    ingredient_id: str
    qty: Decimal = Field(gt=0)
    note: str = Field(min_length=1, max_length=c.MAX_NOTE_LENGTH, description="Which menu is being tried; the only trace of where the ingredient went")


class AdjustmentIn(BaseModel):
    """A manual correction of the balance; the reason is required, so every correction leaves a trace."""

    ingredient_id: str
    qty: Decimal = Field(description="Signed: positive adds, negative removes")
    note: str = Field(min_length=1, max_length=c.MAX_NOTE_LENGTH)


class CauseOut(BaseModel):
    code: str
    label: str
    human_error: bool


class MovementUpdateIn(BaseModel):
    """A field left out stays as it was; the direction of a movement never flips."""

    qty: Decimal | None = None
    note: str | None = Field(None, max_length=c.MAX_NOTE_LENGTH)
    supplier_name: str | None = Field(None, max_length=c.MAX_SUPPLIER_LENGTH)
    unit_price: Decimal | None = Field(None, ge=0, max_digits=c.PRICE_DIGITS, decimal_places=c.PRICE_DECIMALS)
    purchase_date: date | None = None


class MovementOut(BaseModel):
    id: str
    outlet_id: str
    business_day: date
    ingredient_id: str | None
    ingredient_name: str
    kind: str
    unit: str = Field(description="The unit of the ingredient, empty once the ingredient is gone")
    qty: Decimal = Field(description="Signed as on the ledger: arrivals positive, usage and waste negative")
    cause: str | None
    cause_label: str | None
    human_error: bool | None = Field(description="Only for waste: carelessness (true) against natural loss (false)")
    proof_url: str | None
    order_id: str | None
    count_id: str | None
    note: str | None
    supplier_name: str | None
    unit_price: Decimal | None
    total_price: Decimal | None = Field(description="Quantity times unit price")
    # Catatan keluar lama tanpa harga dinilai dengan harga rata-rata bahan sekarang.
    price_estimated: bool = False
    purchase_date: date | None
    opened_qty: Decimal | None = Field(description="Only on a daily use entry")
    remaining_qty: Decimal | None
    user_id: str | None
    user_name: str | None
    created_at: datetime


class MovementPageOut(BaseModel):
    start: date
    end: date
    items: list[MovementOut]
    total: int = Field(description="Every row that matches the filters, not only this page")
    human_error_count: int = Field(description="Waste rows caused by carelessness, over every matching row")
    natural_count: int = Field(description="Waste rows caused by something natural, over every matching row")
    page: int
    size: int


ChangeAction = Literal["update", "delete"]


class CardChangeOut(BaseModel):
    id: str
    card_id: str
    ingredient_id: str | None
    ingredient_name: str
    kind: str = Field(description="Kind of the card: masuk, keluar, rusak, rnd, penyesuaian")
    action: ChangeAction
    fields: list[str] = Field(description="Names of the values that changed; empty for a deletion")
    before: dict[str, str | None] = Field(description="Values before the change, as text; for a deletion, the whole record")
    after: dict[str, str | None] | None = Field(description="Values after the change; None for a deletion")
    unit: str | None
    user_name: str | None = Field(description="Who changed it; None when the change came without a signed-in account")
    changed_at: datetime


class CardChangePageOut(BaseModel):
    items: list[CardChangeOut]
    total: int
    page: int
    size: int
