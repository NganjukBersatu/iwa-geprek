from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import now
from app.core.database import Base


class SalesChannel(Base):
    """Where a branch's sale comes from (the store itself, GrabFood, a voucher); master_id ties the same source across branches."""

    __tablename__ = "sales_channels"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    outlet_id: Mapped[str] = mapped_column(Text)
    master_id: Mapped[str] = mapped_column(Text)
    label: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text)
    commission_percent: Mapped[Decimal] = mapped_column(Numeric(6, 3))
    # PPN charged on the commission and the fixed fee; 0 when the platform's fee already includes it.
    commission_tax_percent: Mapped[Decimal] = mapped_column(Numeric(6, 3), default=Decimal(0))
    # The source's price is the branch price raised by price_markup_percent or price_markup_amount (by price_markup_kind),
    # rounded up to a multiple of price_rounding (0 keeps it exact); a menu in SalesChannelPrice keeps its own price instead.
    price_markup_kind: Mapped[str] = mapped_column(Text, default="percent")
    price_markup_percent: Mapped[Decimal] = mapped_column(Numeric(6, 3), default=Decimal(0))
    price_markup_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal(0))
    price_rounding: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal(0))
    fixed_fee: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal(0))
    # The platform's price already holds the restaurant tax (PB1), so the cashier adds none on top.
    includes_restaurant_tax: Mapped[bool] = mapped_column(Boolean, default=False)
    logo_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    # The cashier must type the order or voucher number the outside party gave, so one sale is never entered twice.
    needs_external_ref: Mapped[bool] = mapped_column(Boolean)
    position: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class SalesChannelPrice(Base):
    """A menu's own price at one sales source, typed by the admin instead of the source's markup."""

    __tablename__ = "sales_channel_prices"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    sales_channel_id: Mapped[str] = mapped_column(Text)
    menu_item_id: Mapped[str] = mapped_column(String)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
