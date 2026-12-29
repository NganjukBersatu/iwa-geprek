"""Ingredient movements read by both the ingredient stock and the turnover reports; balances come from app.core.stock_balances."""
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.money import decimal_of
from app.models.ingredient import IngredientCard
from app.core.branches import branch_filter
from app.core.business_days import within


def card_filter(outlet_id: str | None) -> tuple:
    return (IngredientCard.ingredient_id.is_not(None), *branch_filter(IngredientCard.outlet_id, outlet_id))


def movements_by_kind(db: Session, outlet_id: str | None, start: date, end: date) -> dict[str, dict[str, Decimal]]:
    """Signed movement per ingredient and kind, count adjustments included, so opening plus movements is the stock on the shelf."""
    conditions = [*within(IngredientCard.business_day, start, end), *card_filter(outlet_id)]
    rows = db.execute(
        select(IngredientCard.ingredient_id, IngredientCard.kind, func.coalesce(func.sum(IngredientCard.qty), 0))
        .where(*conditions)
        .group_by(IngredientCard.ingredient_id, IngredientCard.kind)
    ).all()
    movements: dict[str, dict[str, Decimal]] = {}
    for ingredient_id, kind, qty in rows:
        movements.setdefault(ingredient_id, {})[kind] = decimal_of(qty)
    return movements
