"""What each sold line really brought in: the order's promo discount, partner cover and tax shared over its lines, so line reports add up to the order revenue."""
from dataclasses import dataclass

from sqlalchemy import ColumnElement, Select, Subquery, and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.core.orders.promo import KIND_PRODUCT
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.promo import Promo

CENTS = 2


@dataclass(frozen=True)
class NetLines:
    """`subtotal` is the line's share of the order revenue and `tax` the tax taken out of it, usable in any statement on OrderItem and Order passed through `join`; unrounded, so shares always add up."""

    subtotal: ColumnElement
    tax: ColumnElement
    promoted: Subquery | None

    def join(self, statement: Select) -> Select:
        if self.promoted is None:
            return statement
        return statement.outerjoin(self.promoted, self.promoted.c.order_id == OrderItem.order_id)


def net_lines(db: Session, conditions: tuple) -> NetLines:
    """The rule for the orders within `conditions`; a product promo cuts only its own menus, every other reduction cuts all lines alike."""
    reduction = Order.discount + Order.partner_covered
    # Pajak titipan bukan pendapatan; bagian pajak tiap baris mengikuti pajak yang tersimpan saat dijual.
    taxed = case((OrderItem.subtotal > 0, OrderItem.unit_tax * OrderItem.qty / OrderItem.subtotal), else_=0)
    shared = case(
        # Penjualan platform: yang masuk adalah uang diterima, dibagi ke baris menurut nilai menunya.
        (Order.channel_menu_value > 0, OrderItem.subtotal * Order.total / Order.channel_menu_value),
        (reduction == 0, OrderItem.subtotal),
        (Order.total <= 0, 0),
        else_=OrderItem.subtotal * Order.total / (Order.total + reduction),
    )
    used = select(1).where(*conditions, Order.promo_id == Promo.id, Order.discount > 0).correlate(Promo).exists()
    product_promos = db.execute(select(Promo.id, Promo.product_ids).where(Promo.kind == KIND_PRODUCT, used)).all()
    if not product_promos:
        return NetLines(shared * (1 - taxed), shared * taxed, None)

    in_promo = or_(*(and_(Order.promo_id == promo_id, OrderItem.menu_item_id.in_(menu_ids or [])) for promo_id, menu_ids in product_promos))
    promoted = (
        select(OrderItem.order_id.label("order_id"), func.sum(OrderItem.subtotal).label("subtotal"))
        .join(Order, Order.id == OrderItem.order_id)
        .where(*conditions, Order.discount > 0, in_promo)
        .group_by(OrderItem.order_id)
        .subquery()
    )
    # Daftar menu promo bisa diubah setelah transaksi; bila tidak lagi menampung potongannya, potongan dibagi ke semua baris.
    only_promoted = promoted.c.subtotal >= reduction
    cut = case(
        (only_promoted & in_promo, OrderItem.subtotal * (1 - reduction / promoted.c.subtotal)),
        (only_promoted, OrderItem.subtotal),
        else_=shared,
    )
    return NetLines(cut * (1 - taxed), cut * taxed, promoted)


def net_sum(amount: ColumnElement) -> ColumnElement:
    return func.round(func.coalesce(func.sum(amount), 0), CENTS)
