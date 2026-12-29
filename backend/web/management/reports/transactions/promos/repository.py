"""Database reads of the promo report."""
from collections.abc import Sequence

from sqlalchemy import Row, func, select
from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.promo import Promo


def order_count(db: Session, conditions: tuple) -> int:
    return int(db.scalar(select(func.count()).select_from(Order).where(*conditions)) or 0)


def discount_rows(db: Session, conditions: tuple) -> list[tuple]:
    return db.execute(
        select(
            Order.promo_id,
            func.count(),
            func.count().filter(Order.total <= 0),
            func.coalesce(func.sum(Order.discount), 0),
            func.coalesce(func.sum(Order.revenue()), 0),
        )
        .where(*conditions, Order.discount > 0, Order.discount_type.is_(None))
        .group_by(Order.promo_id)
        .order_by(func.sum(Order.discount).desc())
    ).all()


def promos_by_id(db: Session, promo_ids: list[str]) -> dict[str, Promo]:
    if not promo_ids:
        return {}
    return {promo.id: promo for promo in db.scalars(select(Promo).where(Promo.id.in_(promo_ids))).all()}


def manual_rows(db: Session, conditions: tuple) -> Sequence[Row]:
    """(purpose, transactions, discount, cost of the goods that left) of typed discounts, in one query."""
    cost = (
        select(OrderItem.order_id, func.sum(func.coalesce(OrderItem.unit_cost, 0) * OrderItem.qty).label("cost"))
        .join(Order, Order.id == OrderItem.order_id)
        .where(*conditions, Order.discount_type.is_not(None))
        .group_by(OrderItem.order_id)
        .subquery()
    )
    return db.execute(
        select(Order.discount_purpose, func.count(), func.coalesce(func.sum(Order.discount), 0), func.coalesce(func.sum(cost.c.cost), 0))
        .select_from(Order)
        .outerjoin(cost, cost.c.order_id == Order.id)
        .where(*conditions, Order.discount_type.is_not(None))
        .group_by(Order.discount_purpose)
        .order_by(func.sum(Order.discount).desc())
    ).all()
