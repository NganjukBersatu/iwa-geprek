"""HTTP surface of the sales source screen; every rule lives in the service."""
from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.core import uploads
from app.core.auth import readable_outlet_id, require_permission, writable_outlet_id
from app.core.branches import outlet_name, outlet_names
from app.core.database import get_db
from app.core.errors import DomainError, refusal
from app.core.sorting import Sort
from app.models.user import User
from web.management.sales_channels import logo, prices, service
from web.management.sales_channels.constants import PERMISSION_MANAGE
from web.management.sales_channels.mappers import SORTING, menu_price_out, sales_channel_out, save_out, saved_prices_out
from web.management.sales_channels.schemas import (
    MenuPriceOut,
    PricesSaveOut,
    SalesChannelCreateIn,
    SalesChannelOut,
    SalesChannelPricesIn,
    SalesChannelSaveOut,
    SalesChannelUpdateIn,
)
from web.management.sales_channels.upload import RULE

router = APIRouter(prefix="/sales-channels", tags=["web-sales-channels"])


@contextmanager
def _domain_errors() -> Iterator[None]:
    """A business rule that rejects the request becomes the HTTP answer the screen reads."""
    try:
        yield
    except DomainError as error:
        raise refusal(error) from error


@router.get("", response_model=list[SalesChannelOut])
def list_channels(
    sort: Sort = None,
    outlet_id: str | None = Depends(readable_outlet_id),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    channels = service.list_channels(db, outlet_id)
    names = outlet_names(db, [channel.outlet_id for channel in channels])
    return SORTING.apply([sales_channel_out(channel, names.get(channel.outlet_id, "")) for channel in channels], sort)


@router.get("/{channel_id}", response_model=SalesChannelOut)
def get_channel(
    channel_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    # A page opened by its address is not limited to the branch picked in the filter; only a branch-bound account is.
    with _domain_errors():
        channel = service.get(db, user.locked_outlet_id, channel_id)
    return sales_channel_out(channel, outlet_name(db, channel.outlet_id) or "")


@router.post("", response_model=SalesChannelSaveOut, status_code=status.HTTP_201_CREATED)
def create_channel(
    body: SalesChannelCreateIn,
    outlet_id: str = Depends(writable_outlet_id),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    with _domain_errors():
        channel, result = service.create(db, user, outlet_id, body.label, body.model_dump(include=set(service.SETTINGS)), body.all_branches)
    return save_out(channel, result, outlet_names(db, [outlet_id, *(item.outlet_id for item in result.skipped)]))


@router.patch("/{channel_id}", response_model=SalesChannelSaveOut)
def update_channel(
    channel_id: str,
    body: SalesChannelUpdateIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    # The branch is the source's own, so a page opened by its address saves to the branch it shows.
    changes = body.model_dump(exclude_unset=True, exclude={"all_branches"})
    with _domain_errors():
        outlet_id = service.get(db, user.locked_outlet_id, channel_id).outlet_id
        channel, result = service.update(db, user, outlet_id, channel_id, changes, body.all_branches)
    return save_out(channel, result, outlet_names(db, [outlet_id, *(item.outlet_id for item in result.skipped)]))


@router.get("/{channel_id}/prices", response_model=list[MenuPriceOut])
def list_prices(
    channel_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    with _domain_errors():
        rows = prices.price_list(db, user, channel_id)
    return [menu_price_out(row) for row in rows]


@router.put("/{channel_id}/prices", response_model=PricesSaveOut)
def save_prices(
    channel_id: str,
    body: SalesChannelPricesIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    with _domain_errors():
        result = prices.save_prices(db, user, channel_id, body)
    return saved_prices_out(result, outlet_names(db, [item.outlet_id for item in result.skipped]))


@router.post("/{channel_id}/logo", response_model=SalesChannelOut)
async def replace_logo(
    channel_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    with _domain_errors():
        image = await uploads.receive(file, RULE)
        channel = logo.replace(db, user, channel_id, image)
    return sales_channel_out(channel, outlet_name(db, channel.outlet_id) or "")


@router.delete("/{channel_id}/logo", response_model=SalesChannelOut)
def remove_logo(
    channel_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    with _domain_errors():
        channel = logo.remove(db, user, channel_id)
    return sales_channel_out(channel, outlet_name(db, channel.outlet_id) or "")
