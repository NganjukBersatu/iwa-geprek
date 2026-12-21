from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from web.management.ingredient_counts import constants as c
from web.management.reports.inventory.ingredient_stock.schemas import IngredientStockOut


class CountLineIn(BaseModel):
    ingredient_id: str
    counted: Decimal = Field(ge=0, le=Decimal("999999999"), max_digits=12, decimal_places=3, description="What is physically there, in the unit of the ingredient")


class CountCloseIn(BaseModel):
    note: str | None = Field(None, max_length=c.MAX_NOTE_LENGTH)
    lines: list[CountLineIn] = Field(max_length=c.MAX_LINES, description="Only the ingredients that were counted")


class CountOut(BaseModel):
    id: str
    outlet_id: str
    outlet_name: str
    start: date
    end: date
    note: str | None
    user_name: str | None
    ingredient_count: int
    source: str
    created_at: datetime


class DraftLineIn(BaseModel):
    ingredient_id: str
    counted: Decimal | None = Field(None, ge=0, le=Decimal("999999999"), max_digits=12, decimal_places=3, description="Empty removes the ingredient from the draft")


class CountDraftIn(BaseModel):
    lines: list[DraftLineIn] = Field(min_length=1, max_length=c.MAX_LINES)


class DraftLineOut(BaseModel):
    ingredient_id: str
    counted: Decimal
    user_name: str | None
    updated_at: datetime


class CountDraftOut(BaseModel):
    lines: list[DraftLineOut]


class CountLinesIn(BaseModel):
    """Counted figures to set on a closed count: an ingredient already in it is changed, one that is not is added."""

    lines: list[CountLineIn] = Field(min_length=1, max_length=c.MAX_LINES)


class CountDetailOut(CountOut):
    report: IngredientStockOut
    # Hanya opname terakhir cabang yang bisa diubah atau dibatalkan.
    latest: bool
