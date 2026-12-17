"""Database reads of the busy-products report."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.orders.net_lines import net_lines
from app.core.search import contains
from app.models.order import Order
from app.models.order_item import OrderItem
from app.core.sql_time import wib_hour
from web.management.reports.menu.busy_sales.repository import moment_of, slot_columns
from web.management.reports.menu.time_slots import Moment


def sold_at(hour: int | None) -> tuple:
    """The condition of one chosen WIB hour, or none."""
    return () if hour is None else (wib_hour(Order.created_at) == hour,)


def product_lines(db: Session, conditions: tuple, search: str | None, with_minute: bool) -> list[tuple[str, Moment, object, object, int]]:
    """(menu name, moment, qty, net revenue, orders) grouped in SQL, optionally narrowed by name: one query, however many lines there are. Revenue is unrounded so its sum stays exact."""
    filters = list(conditions)
    if search and search.strip():
        filters.append(contains(OrderItem.menu_item_name, search.strip()))
    columns = slot_columns(with_minute)
    net = net_lines(db, conditions)
    statement = (
        select(OrderItem.menu_item_name, *columns, func.sum(OrderItem.qty), func.sum(net.subtotal), func.count(func.distinct(Order.id)))
        .join(Order, OrderItem.order_id == Order.id)
        .where(*filters)
        .group_by(OrderItem.menu_item_name, *columns)
    )
    rows = db.execute(net.join(statement)).all()
    width = len(columns)
    return [(row[0], moment_of(row[1:], with_minute), row[1 + width], row[2 + width], row[3 + width]) for row in rows]
