from decimal import Decimal

from sqlalchemy import Integer, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class OrderItem(Base):
    """A sold line; name, price, and cost are snapshots taken at checkout."""

    __tablename__ = "order_items"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    order_id: Mapped[str] = mapped_column(String)
    menu_item_id: Mapped[str | None] = mapped_column(String, nullable=True)
    menu_item_name: Mapped[str] = mapped_column(String(255))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    # Pajak di dalam unit_price saat dijual; ekstra tidak dikenai pajak.
    unit_tax: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=Decimal("0"), server_default=text("0"))
    qty: Mapped[int] = mapped_column(Integer)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)
