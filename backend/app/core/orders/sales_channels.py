"""The one door for where a branch's sales come from; every branch always has its own store source."""
import uuid
from decimal import ROUND_CEILING, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import master_id
from app.core.money import round_rupiah
from app.core.pricing import base_price_map
from app.models.menu_item import MenuItem
from app.models.sales_channel import SalesChannel, SalesChannelPrice

KIND_STORE = "store"
KIND_THIRD_PARTY = "third_party"
STORE_LABEL = "Outlet"
MARKUP_PERCENT = "percent"
MARKUP_AMOUNT = "amount"
MARKUP_KINDS = (MARKUP_PERCENT, MARKUP_AMOUNT)
PERCENT = Decimal(100)


def seed_defaults(db: Session, outlet_id: str) -> None:
    """The store source a new branch starts with, sharing its master id with the other branches; the caller commits."""
    db.add(
        SalesChannel(
            id=str(uuid.uuid4()),
            outlet_id=outlet_id,
            master_id=master_id.for_new_row(db, SalesChannel, SalesChannel.label, STORE_LABEL, outlet_id),
            label=STORE_LABEL,
            kind=KIND_STORE,
            commission_percent=Decimal("0"),
            needs_external_ref=False,
            position=0,
            is_active=True,
        )
    )
    db.flush()


def auto_price(base: Decimal, channel: SalesChannel) -> Decimal:
    """The branch price raised by the source's markup, then rounded up to its rounding step; the store source keeps the branch price."""
    if channel.kind == KIND_STORE:
        return base
    if channel.price_markup_kind == MARKUP_AMOUNT:
        raised = base + Decimal(channel.price_markup_amount)
    else:
        raised = base * (1 + Decimal(channel.price_markup_percent) / PERCENT)
    step = Decimal(channel.price_rounding)
    if step <= 0:
        return round_rupiah(raised)
    return (raised / step).to_integral_value(rounding=ROUND_CEILING) * step


def custom_prices(db: Session, channel_id: str, menu_ids: list[str]) -> dict[str, Decimal]:
    if not menu_ids:
        return {}
    rows = db.execute(
        select(SalesChannelPrice.menu_item_id, SalesChannelPrice.price).where(
            SalesChannelPrice.sales_channel_id == channel_id, SalesChannelPrice.menu_item_id.in_(menu_ids)
        )
    ).all()
    return {menu_id: Decimal(str(price)) for menu_id, price in rows}


def channel_prices(db: Session, channel: SalesChannel, menus: list[MenuItem]) -> dict[str, tuple[Decimal, Decimal, Decimal | None]]:
    """Per menu: the branch price, the price the markup gives, and the admin's own price when typed; two queries for any number of menus."""
    bases = base_price_map(db, channel.outlet_id, menus)
    customs = custom_prices(db, channel.id, list(bases))
    return {menu_id: (base, auto_price(base, channel), customs.get(menu_id)) for menu_id, base in bases.items()}
