"""Database reads of the categories report."""
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.menu_item import MenuItem
from app.models.order import Order
from app.models.order_item import OrderItem
from app.core.branches import branch_filter
from app.core.orders.net_lines import net_lines, net_sum


def sales_by_category_and_menu(db: Session, conditions: tuple) -> list:
    """(category name, menu id, menu name, qty, net revenue, known cost, lines, costed lines); the category comes from today's catalogue since lines do not keep it."""
    net = net_lines(db, conditions)
    return db.execute(
        net.join(
            select(
                Category.name,
                OrderItem.menu_item_id,
                func.max(OrderItem.menu_item_name),
                func.coalesce(func.sum(OrderItem.qty), 0),
                net_sum(net.subtotal),
                func.coalesce(func.sum(OrderItem.qty * OrderItem.unit_cost), 0),
                func.count(OrderItem.id),
                func.count(OrderItem.unit_cost),
            )
            .select_from(OrderItem)
            .join(Order, Order.id == OrderItem.order_id)
        )
        .outerjoin(MenuItem, MenuItem.id == OrderItem.menu_item_id)
        .outerjoin(Category, Category.id == MenuItem.category_id)
        .where(*conditions)
        .group_by(Category.name, OrderItem.menu_item_id)
    ).all()


def revenue_by_category(db: Session, conditions: tuple) -> list:
    """(nama kategori, menu masih ada, omzet) untuk periode pembanding, dalam satu query."""
    deleted = OrderItem.menu_item_id.is_(None)
    net = net_lines(db, conditions)
    return list(
        db.execute(
            net.join(
                select(Category.name, deleted, net_sum(net.subtotal))
                .select_from(OrderItem)
                .join(Order, Order.id == OrderItem.order_id)
            )
            .outerjoin(MenuItem, MenuItem.id == OrderItem.menu_item_id)
            .outerjoin(Category, Category.id == MenuItem.category_id)
            .where(*conditions)
            .group_by(Category.name, deleted)
        ).all()
    )


def first_sale_day(db: Session, outlet_id: str | None) -> date | None:
    """Business day of the very first order, so a comparison knows whether the earlier period was sold in full."""
    return db.scalar(select(func.min(Order.business_day)).where(*branch_filter(Order.outlet_id, outlet_id)))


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
