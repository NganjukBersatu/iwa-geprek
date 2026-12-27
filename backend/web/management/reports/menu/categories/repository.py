"""Database reads of the categories report."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import and_, case, func, not_, select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.menu_item import MenuItem
from app.models.order import Order
from app.models.order_item import OrderItem
from app.core.branches import branch_filter
from app.core.money import decimal_of
from app.core.orders.net_lines import net_lines


PROMO_SOURCE = "promo"
PARTNER_SOURCE = "partner"
PLATFORM_SOURCE = "platform"


def sales_by_category_and_menu(db: Session, conditions: tuple) -> list:
    """One row per business day, menu and discount source; the category comes from today's catalogue since lines do not keep it.

    Columns: day, category, menu id, menu name, menu group, discount source, qty, known cost, lines, costed lines,
    then qty and money of full, discounted and free lines, and the partner's part of what was taken off.
    """
    net = net_lines(db, conditions)
    paid = net.subtotal
    # Menu yang sudah dihapus kehilangan id-nya, jadi dipisah menurut nama saat dijual.
    deleted_name = case((OrderItem.menu_item_id.is_(None), OrderItem.menu_item_name)).label("deleted_name")
    source = case(
        (Order.sales_channel_id.is_not(None), PLATFORM_SOURCE),
        (Order.discount_type.is_not(None), Order.discount_purpose),
        (Order.discount > 0, PROMO_SOURCE),
        else_=PARTNER_SOURCE,
    ).label("discount_source")
    reduced = paid < OrderItem.subtotal
    free = and_(paid == 0, OrderItem.subtotal > 0)
    full = not_(reduced)
    discounted = and_(reduced, not_(free))
    partner_part = (OrderItem.subtotal - paid) * Order.partner_covered / func.nullif(Order.discount + Order.partner_covered, 0)

    def summed(condition, value):
        return func.coalesce(func.sum(case((condition, value), else_=0)), 0)

    statement = (
        select(
            Order.business_day,
            Category.name,
            OrderItem.menu_item_id,
            func.max(OrderItem.menu_item_name),
            Category.menu_group,
            source,
            func.coalesce(func.sum(OrderItem.qty), 0),
            func.coalesce(func.sum(OrderItem.qty * OrderItem.unit_cost), 0),
            func.count(OrderItem.id),
            func.count(OrderItem.unit_cost),
            summed(full, OrderItem.qty),
            summed(full, paid),
            summed(discounted, OrderItem.qty),
            summed(discounted, OrderItem.subtotal),
            summed(discounted, paid),
            summed(free, OrderItem.qty),
            summed(free, OrderItem.subtotal),
            summed(reduced, func.coalesce(partner_part, 0)),
            deleted_name,
        )
        .select_from(OrderItem)
        .join(Order, Order.id == OrderItem.order_id)
    )
    return db.execute(
        net.join(statement)
        .outerjoin(MenuItem, MenuItem.id == OrderItem.menu_item_id)
        .outerjoin(Category, Category.id == MenuItem.category_id)
        .where(*conditions)
        .group_by(Order.business_day, Category.name, Category.menu_group, OrderItem.menu_item_id, deleted_name, source)
    ).all()


def sales_total(db: Session, conditions: tuple) -> Decimal:
    """Total penjualan yang dibayar, angka yang sama dengan ringkasan penjualan."""
    return decimal_of(db.scalar(select(func.sum(Order.total)).where(*conditions)))


def menus_with_category(db: Session) -> list[tuple[MenuItem, str | None]]:
    """Every menu item with its category name, ordered by category then name."""
    rows = db.execute(
        select(MenuItem, Category.name)
        .outerjoin(Category, Category.id == MenuItem.category_id)
        .order_by(Category.name, MenuItem.name)
    ).all()
    return [(menu, category) for menu, category in rows]


def last_sold(db: Session, menu_ids: list[str], outlet_id: str | None) -> dict[str, datetime]:
    """Latest non-voided sale of each menu item over all time."""
    if not menu_ids:
        return {}
    return dict(
        db.execute(
            select(OrderItem.menu_item_id, func.max(Order.created_at))
            .join(Order, Order.id == OrderItem.order_id)
            .where(
                OrderItem.menu_item_id.in_(menu_ids),
                Order.voided_at.is_(None),
                *branch_filter(Order.outlet_id, outlet_id),
            )
            .group_by(OrderItem.menu_item_id)
        ).all()
    )
