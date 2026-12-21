from decimal import Decimal
"""Reads of the ingredient ledger; no rule lives here."""
from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.search import contains
from app.models.category import Unit
from app.core.ingredients.ledger import manual_use_clause
from app.models.ingredient import INGREDIENT_WASTE, Ingredient, IngredientCard, IngredientCardChange
from app.models.user import User
from app.core.ingredients.causes import HUMAN_ERROR_CODES
from app.core.business_days import ingredient_cards_in
from app.core.sorting import SqlSorting

USE_KIND = "use"

SORTING = SqlSorting(
    columns={
        "ingredient": IngredientCard.ingredient_name,
        "business_day": IngredientCard.business_day,
        "created_at": IngredientCard.created_at,
        "qty": func.abs(IngredientCard.qty),
        "cause": IngredientCard.cause,
        "user": func.coalesce(User.name, User.username),
    },
    default=(IngredientCard.business_day.desc(), IngredientCard.created_at.desc()),
    tiebreak=IngredientCard.id,
)


def page_of(
    db: Session, start: date, end: date, outlet_id: str | None, kind: str | None, search: str | None, sort: str | None, page: int, size: int, ingredient_id: str | None = None
) -> tuple[list[tuple[IngredientCard, str | None, str | None, Decimal | None]], int, int, int]:
    filters = [
        *ingredient_cards_in(start, end, outlet_id),
    ]
    if ingredient_id:
        filters.append(IngredientCard.ingredient_id == ingredient_id)
    if kind == USE_KIND:
        filters.append(manual_use_clause())
    elif kind:
        filters.append(IngredientCard.kind == kind)
    if search:
        filters.append(or_(contains(IngredientCard.ingredient_name, search), contains(IngredientCard.note, search)))
    total = db.scalar(select(func.count()).select_from(IngredientCard).where(*filters)) or 0
    count = lambda *extra: db.scalar(select(func.count()).select_from(IngredientCard).where(*filters, *extra)) or 0  # noqa: E731
    human = count(IngredientCard.kind == INGREDIENT_WASTE, IngredientCard.cause.in_(HUMAN_ERROR_CODES))
    natural = count(IngredientCard.kind == INGREDIENT_WASTE, IngredientCard.cause.is_not(None), IngredientCard.cause.not_in(HUMAN_ERROR_CODES))
    rows = db.execute(
        select(IngredientCard, func.coalesce(User.name, User.username), Unit.name, Ingredient.unit_price)
        .outerjoin(User, User.id == IngredientCard.user_id)
        .outerjoin(Ingredient, Ingredient.id == IngredientCard.ingredient_id)
        .outerjoin(Unit, Unit.id == Ingredient.unit_id)
        .where(*filters)
        .order_by(*SORTING.order_by(sort))
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    return [(card, name, unit, price) for card, name, unit, price in rows], total, human, natural


def with_user(db: Session, card_id: str) -> tuple[IngredientCard, str | None, str | None, Decimal | None] | None:
    row = db.execute(
        select(IngredientCard, func.coalesce(User.name, User.username), Unit.name, Ingredient.unit_price)
        .outerjoin(User, User.id == IngredientCard.user_id)
        .outerjoin(Ingredient, Ingredient.id == IngredientCard.ingredient_id)
        .outerjoin(Unit, Unit.id == Ingredient.unit_id)
        .where(IngredientCard.id == card_id)
    ).first()
    return (row[0], row[1], row[2], row[3]) if row else None


def suppliers(db: Session, outlet_id: str | None, limit: int) -> list[str]:
    filters = [IngredientCard.supplier_name.is_not(None)]
    if outlet_id:
        filters.append(IngredientCard.outlet_id == outlet_id)
    return list(db.scalars(select(IngredientCard.supplier_name).where(*filters).distinct().order_by(IngredientCard.supplier_name).limit(limit)))


def find_card(db: Session, card_id: str) -> IngredientCard | None:
    return db.get(IngredientCard, card_id)


def changes_page(
    db: Session, outlet_id: str | None, card_id: str | None, ingredient_id: str | None, action: str | None, page: int, size: int
) -> tuple[list[tuple[IngredientCardChange, str | None, str | None]], int]:
    """Jejak perubahan, terbaru di atas, dengan nama pengubah dan satuan bahan."""
    filters = []
    if outlet_id:
        filters.append(IngredientCardChange.outlet_id == outlet_id)
    if card_id:
        filters.append(IngredientCardChange.card_id == card_id)
    if ingredient_id:
        filters.append(IngredientCardChange.ingredient_id == ingredient_id)
    if action:
        filters.append(IngredientCardChange.action == action)
    total = db.scalar(select(func.count()).select_from(IngredientCardChange).where(*filters)) or 0
    rows = db.execute(
        select(IngredientCardChange, func.coalesce(User.name, User.username), Unit.name)
        .outerjoin(User, User.id == IngredientCardChange.user_id)
        .outerjoin(Ingredient, Ingredient.id == IngredientCardChange.ingredient_id)
        .outerjoin(Unit, Unit.id == Ingredient.unit_id)
        .where(*filters)
        .order_by(IngredientCardChange.changed_at.desc(), IngredientCardChange.id)
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    return [(change, name, unit) for change, name, unit in rows], total
