import unicodedata
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from web.management.sales_channels.constants import MAX_FIXED_FEE, MAX_LABEL_LENGTH, MAX_MARKUP_AMOUNT, MAX_PERCENT, MAX_PRICE, MAX_PRICE_ROUNDING, MAX_PRICED_MENUS


# "percent" raises the branch price by price_markup_percent, "amount" by price_markup_amount rupiah.
MarkupKind = Literal["percent", "amount"]


def _tidy(value: object) -> object:
    """NFC and single spaces before the length rule runs, so the same name is always stored and compared the same way."""
    return " ".join(unicodedata.normalize("NFC", value).split()) if isinstance(value, str) else value


class SalesChannelCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1, max_length=MAX_LABEL_LENGTH)
    commission_percent: Decimal = Field(Decimal("0"), ge=0, le=MAX_PERCENT, decimal_places=3)
    commission_tax_percent: Decimal = Field(Decimal("0"), ge=0, le=MAX_PERCENT, decimal_places=3)
    price_markup_kind: MarkupKind = "percent"
    price_markup_percent: Decimal = Field(Decimal("0"), ge=0, le=MAX_PERCENT, decimal_places=3)
    price_markup_amount: Decimal = Field(Decimal("0"), ge=0, le=MAX_MARKUP_AMOUNT, decimal_places=2)
    price_rounding: Decimal = Field(Decimal("0"), ge=0, le=MAX_PRICE_ROUNDING, decimal_places=2)
    fixed_fee: Decimal = Field(Decimal("0"), ge=0, le=MAX_FIXED_FEE, decimal_places=2)
    includes_restaurant_tax: bool = False
    needs_external_ref: bool = False
    # Saved as well at every other active branch, under the same master id.
    all_branches: bool = False

    @field_validator("label", mode="before")
    @classmethod
    def _tidy_label(cls, value: object) -> object:
        return _tidy(value)


class SalesChannelUpdateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str | None = Field(None, min_length=1, max_length=MAX_LABEL_LENGTH)
    commission_percent: Decimal | None = Field(None, ge=0, le=MAX_PERCENT, decimal_places=3)
    commission_tax_percent: Decimal | None = Field(None, ge=0, le=MAX_PERCENT, decimal_places=3)
    price_markup_kind: MarkupKind | None = None
    price_markup_percent: Decimal | None = Field(None, ge=0, le=MAX_PERCENT, decimal_places=3)
    price_markup_amount: Decimal | None = Field(None, ge=0, le=MAX_MARKUP_AMOUNT, decimal_places=2)
    price_rounding: Decimal | None = Field(None, ge=0, le=MAX_PRICE_ROUNDING, decimal_places=2)
    fixed_fee: Decimal | None = Field(None, ge=0, le=MAX_FIXED_FEE, decimal_places=2)
    includes_restaurant_tax: bool | None = None
    needs_external_ref: bool | None = None
    is_active: bool | None = None
    position: int | None = Field(None, ge=0)
    all_branches: bool = False

    @field_validator("label", mode="before")
    @classmethod
    def _tidy_label(cls, value: object) -> object:
        return _tidy(value)


class SalesChannelOut(BaseModel):
    id: str
    outlet_id: str
    outlet_name: str
    label: str
    # "store" is the branch's own counter and cannot be changed; "third_party" is GrabFood, a voucher, and the like.
    kind: str
    commission_percent: Decimal
    commission_tax_percent: Decimal
    price_markup_kind: str
    price_markup_percent: Decimal
    price_markup_amount: Decimal
    price_rounding: Decimal
    fixed_fee: Decimal
    includes_restaurant_tax: bool
    needs_external_ref: bool
    logo_url: str | None
    position: int
    is_active: bool


class SkippedBranchOut(BaseModel):
    outlet_name: str
    reason: str


class SalesChannelSaveOut(BaseModel):
    """The saved source, how many branches now hold it, and the branches left alone with the reason."""

    channel: SalesChannelOut
    branches: int
    skipped: list[SkippedBranchOut]


class MenuPriceOut(BaseModel):
    menu_id: str
    name: str
    category_name: str | None
    # Harga outlet sebelum pajak dan layanan, harga hasil kenaikan sumber, dan harga yang diketik admin bila ada.
    branch_price: Decimal
    auto_price: Decimal
    custom_price: Decimal | None


class MenuPriceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    menu_id: str = Field(min_length=1, max_length=64)
    # Kosong berarti menu ini kembali memakai harga hasil kenaikan sumber.
    price: Decimal | None = Field(None, ge=0, le=MAX_PRICE, decimal_places=2)


class SalesChannelPricesIn(BaseModel):
    """The markup and the menus' own prices, saved together so the price list never shows half of a change."""

    model_config = ConfigDict(extra="forbid")

    price_markup_kind: MarkupKind
    price_markup_percent: Decimal = Field(ge=0, le=MAX_PERCENT, decimal_places=3)
    price_markup_amount: Decimal = Field(ge=0, le=MAX_MARKUP_AMOUNT, decimal_places=2)
    price_rounding: Decimal = Field(ge=0, le=MAX_PRICE_ROUNDING, decimal_places=2)
    prices: list[MenuPriceIn] = Field(default_factory=list, max_length=MAX_PRICED_MENUS)
    all_branches: bool = False


class PricesSaveOut(BaseModel):
    """How many branches hold the saved price list, counting its own, and the branches left alone with the reason."""

    branches: int
    skipped: list[SkippedBranchOut]
