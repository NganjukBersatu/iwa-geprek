"""Database reads of the extras report."""
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.orders.net_lines import net_lines, net_sum
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.order_item_option import EXTRA, OrderItemOption


def line_revenue(db: Session, conditions: tuple):
    net = net_lines(db, conditions)
    return db.scalar(
        net.join(
            select(net_sum(net.subtotal))
            .select_from(OrderItem)
            .join(Order, OrderItem.order_id == Order.id)
        )
        .where(*conditions)
    )


def extra_sales(db: Session, conditions: tuple) -> list:
    """Quantity, transactions, net revenue at the price sold, and known cost per extra; an extra carries the same share of the discount as its line."""
    net = net_lines(db, conditions)
    units = OrderItemOption.qty * OrderItem.qty
    revenue = OrderItemOption.price * units * func.coalesce(net.subtotal / func.nullif(OrderItem.subtotal, 0), 1)
    costed = OrderItemOption.unit_cost.is_not(None)
    statement = (
        select(
            OrderItemOption.name.label("extra_name"),
            func.coalesce(func.sum(units), 0).label("quantity"),
            func.count(func.distinct(OrderItem.order_id)).label("transactions"),
            net_sum(revenue).label("revenue"),
            func.coalesce(func.sum(case((costed, OrderItemOption.unit_cost * units), else_=0)), 0).label("cost"),
            net_sum(case((costed, revenue), else_=0)).label("costed_revenue"),
            func.coalesce(func.sum(case((costed, 1), else_=0)), 0).label("costed_lines"),
        )
        .select_from(OrderItemOption)
        .join(OrderItem, OrderItemOption.order_item_id == OrderItem.id)
        .join(Order, OrderItem.order_id == Order.id)
        .where(OrderItemOption.kind == EXTRA, *conditions)
        .group_by(OrderItemOption.name)
    )
    return db.execute(net.join(statement)).all()
