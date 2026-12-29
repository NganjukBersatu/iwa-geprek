from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from web.management.reports.inventory.ingredient_stock.domain import ReplacementStatus


class IngredientStockRowOut(BaseModel):
    ingredient_id: str
    name: str
    category: str | None
    unit: str
    indirect: bool = Field(description="Not taken by recipes; a count below the system stock is its use, not shrinkage")
    unit_price: Decimal
    opening_stock: Decimal
    purchased: Decimal
    used: Decimal
    wasted: Decimal
    rnd: Decimal
    adjustment: Decimal
    closing_stock: Decimal
    book_stock: Decimal = Field(description="System stock the count is held against: at the moment of the count, or the closing stock when there is none")
    counted: Decimal | None
    difference: Decimal | None
    shrink_percent: Decimal | None
    book_value: Decimal
    counted_value: Decimal | None
    difference_value: Decimal | None
    shrink_tolerance: Decimal
    replacement_status: ReplacementStatus
    usage_per_day: Decimal | None = Field(None, description="Indirect ingredients on a saved count: use per day since the count before")
    usual_per_day: Decimal | None = Field(None, description="The average use per day of the few spans before")
    usage_spike: bool = Field(False, description="Use per day rose above the usual by more than the ingredient's limit")


class IngredientStockOut(BaseModel):
    start: date
    end: date
    count_id: str | None
    total_replacement: Decimal | None
    total_tolerated_value: Decimal | None
    check_count: int
    rows: list[IngredientStockRowOut]
