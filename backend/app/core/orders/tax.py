"""The tax inside an order total, kept apart so reports never count it as revenue."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.money import decimal_of
from app.core.orders.net_lines import net_lines, net_sum
from app.models.order import Order
from app.models.order_item import OrderItem


def settle(db: Session, order: Order) -> None:
    """Sets order.tax_total to the tax of its lines after discounts; call once order.total and order.discount are final."""
    db.flush()
    lines = net_lines(db, (Order.id == order.id,))
    statement = select(net_sum(lines.tax)).select_from(OrderItem).join(Order, Order.id == OrderItem.order_id).where(Order.id == order.id)
    order.tax_total = decimal_of(db.scalar(lines.join(statement)))
