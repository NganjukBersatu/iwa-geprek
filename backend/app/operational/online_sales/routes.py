"""The till's list of platform sales and their cancellation; a new one is recorded through POST /orders, so resends and the offline queue behave the same."""
from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import require_permission
from app.core.database import get_db
from app.core.errors import DomainError
from app.core.finance import session_control
from app.core.orders import create, online_sales
from app.models.device import Device
from app.models.user import User
from app.operational.device import cashier_tablet

router = APIRouter(prefix="/online-sales", tags=["v2-operational-online-sales"])


class SourceOut(BaseModel):
    id: str
    label: str
    needs_external_ref: bool


class SaleLineOut(BaseModel):
    name: str
    qty: int


class SaleOut(BaseModel):
    id: str
    source: str
    external_ref: str | None
    received: Decimal
    created_at: datetime
    items: list[SaleLineOut]
    voided: bool
    void_reason: str | None
    mine: bool


class OnlineSalesOut(BaseModel):
    sources: list[SourceOut]
    # Penjualan pada sesi kasir yang sedang berjalan; kosong bila belum ada sesi.
    sales: list[SaleOut]


class CancelIn(BaseModel):
    reason: str = Field(min_length=1, max_length=online_sales.MAX_REASON_LENGTH)


@router.get("", response_model=OnlineSalesOut)
def listing(device: Device = Depends(cashier_tablet), db: Session = Depends(get_db), user: User = Depends(require_permission(create.PERMISSION))):
    session = session_control.active_of(db, user.id)
    sold = online_sales.of_session(db, session.id) if session and session.outlet_id == device.outlet_id else []
    return OnlineSalesOut(
        sources=[SourceOut(id=row.id, label=row.label, needs_external_ref=row.needs_external_ref) for row in online_sales.sources_of(db, device.outlet_id)],
        sales=[
            SaleOut(
                id=order.id,
                source=order.sales_channel_label or "",
                external_ref=order.external_ref,
                received=order.total,
                created_at=order.created_at,
                items=[SaleLineOut(name=item.menu_item_name, qty=item.qty) for item in items],
                voided=order.voided_at is not None,
                void_reason=order.void_reason,
                mine=order.cashier_id == user.id,
            )
            for order, items in sold
        ],
    )


@router.post("/{order_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
def cancel(
    order_id: str,
    body: CancelIn,
    device: Device = Depends(cashier_tablet),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(create.PERMISSION)),
):
    try:
        online_sales.cancel(db, user, order_id, device.outlet_id, body.reason)
    except DomainError as error:
        raise HTTPException(status_code=error.status, detail=error.message) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
