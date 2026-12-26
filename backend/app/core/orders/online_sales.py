"""A sale that came in through a delivery platform: an order with its source, whose money never enters the drawer."""
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.core.finance import session_control
from app.core.orders import void
from app.core.orders.sales_channels import KIND_THIRD_PARTY
from app.models.cash_session import CashSessionStatus
from app.models.order import ONLINE_METHOD, Order
from app.models.order_item import OrderItem
from app.models.sales_channel import SalesChannel
from app.models.user import User

MAX_REF_LENGTH = 40
MAX_REASON_LENGTH = 255
NOT_FOUND = 404
CONFLICT = 409

UNKNOWN_CHANNEL = "Sumber penjualan tidak dikenal di cabang ini. Muat ulang daftar sumber."
CHANNEL_OFF = "Sumber penjualan '{label}' sedang dimatikan."
REF_REQUIRED = "Kode pesanan wajib diisi untuk {label}."
REF_TAKEN = "Kode pesanan {ref} dari {label} sudah dicatat."
BAD_RECEIVED = "Uang diterima harus bilangan bulat lebih dari 0."
SALE_NOT_FOUND = "Penjualan online tidak ditemukan."
REASON_REQUIRED = "Alasan pembatalan wajib diisi."
SESSION_CLOSED = "Sesi penjualan ini sudah ditutup. Minta penanggung jawab membatalkannya dari Riwayat Sesi di web."


@dataclass(frozen=True)
class OnlineSale:
    channel_id: str
    external_ref: str | None
    received: Decimal


def sources_of(db: Session, outlet_id: str) -> list[SalesChannel]:
    return list(
        db.scalars(
            select(SalesChannel)
            .where(SalesChannel.outlet_id == outlet_id, SalesChannel.kind == KIND_THIRD_PARTY, SalesChannel.is_active.is_(True))
            .order_by(SalesChannel.position, SalesChannel.label)
        ).all()
    )


def is_taken(db: Session, order: Order) -> bool:
    """Whether another valid sale of the branch already holds this source's order code."""
    if order.external_ref is None:
        return False
    statement = select(Order.id).where(
        Order.outlet_id == order.outlet_id,
        Order.sales_channel_id == order.sales_channel_id,
        func.upper(Order.external_ref) == order.external_ref.upper(),
        Order.voided_at.is_(None),
        Order.id != order.id,
    )
    return db.scalar(statement.limit(1)) is not None


def taken_error(order: Order) -> DomainError:
    return DomainError(REF_TAKEN.format(ref=order.external_ref, label=order.sales_channel_label), status=CONFLICT)


def mark(db: Session, order: Order, sale: OnlineSale, queued: bool) -> None:
    """Fills the source on a new order; a queued sale already happened, so a later switch-off does not refuse it."""
    channel = db.get(SalesChannel, sale.channel_id)
    if channel is None or channel.outlet_id != order.outlet_id or channel.kind != KIND_THIRD_PARTY:
        raise DomainError(UNKNOWN_CHANNEL)
    if not queued and not channel.is_active:
        raise DomainError(CHANNEL_OFF.format(label=channel.label))
    ref = (sale.external_ref or "").strip() or None
    if ref is None and channel.needs_external_ref:
        raise DomainError(REF_REQUIRED.format(label=channel.label))
    if sale.received <= 0 or sale.received != sale.received.to_integral_value():
        raise DomainError(BAD_RECEIVED)
    order.sales_channel_id = channel.id
    order.sales_channel_label = channel.label
    order.external_ref = ref
    order.payment_method = ONLINE_METHOD
    order.payment_method_label = channel.label


def of_session(db: Session, session_id: str) -> list[tuple[Order, list[OrderItem]]]:
    orders = db.scalars(
        select(Order).where(Order.cash_session_id == session_id, Order.sales_channel_id.is_not(None)).order_by(Order.created_at.desc(), Order.id)
    ).all()
    lines: dict[str, list[OrderItem]] = {order.id: [] for order in orders}
    if orders:
        for item in db.scalars(select(OrderItem).where(OrderItem.order_id.in_(list(lines))).order_by(OrderItem.id)).all():
            lines[item.order_id].append(item)
    return [(order, lines[order.id]) for order in orders]


def cancel(db: Session, user: User, order_id: str, outlet_id: str, reason: str) -> None:
    """The cashier takes back their own record while their session still runs; a resend finds it already cancelled."""
    order = db.scalar(select(Order).where(Order.id == order_id, Order.outlet_id == outlet_id).with_for_update())
    if order is None or order.sales_channel_id is None or order.cashier_id != user.id:
        raise DomainError(SALE_NOT_FOUND, status=NOT_FOUND)
    if order.voided_at is not None:
        db.rollback()
        return
    if not reason.strip():
        raise DomainError(REASON_REQUIRED)
    session = session_control.held(db, order.cash_session_id)
    if session is None or session.status != CashSessionStatus.OPEN:
        raise DomainError(SESSION_CLOSED, status=CONFLICT)
    void.apply_void(db, order, reason[:MAX_REASON_LENGTH], user.id)
    db.commit()
