"""The price list of one sales source: its markup and the menus whose price the admin typed, optionally saved at every branch."""
import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import CONFLICT, DomainError
from app.core.orders.sales_channels import KIND_STORE, channel_prices
from app.models.menu_item import MenuItem
from app.models.sales_channel import SalesChannel, SalesChannelPrice
from app.models.user import User
from web.management.sales_channels import messages, repository, service
from web.management.sales_channels.domain import ONLY_HERE, MenuPrice, SaveResult
from web.management.sales_channels.schemas import SalesChannelPricesIn


def _priced(db: Session, user: User, channel_id: str) -> SalesChannel:
    channel = service.get(db, user.locked_outlet_id, channel_id)
    if channel.kind == KIND_STORE:
        raise DomainError(messages.STORE_NOT_PRICED, status=CONFLICT)
    return channel


def price_list(db: Session, user: User, channel_id: str) -> list[MenuPrice]:
    channel = _priced(db, user, channel_id)
    menus = repository.sold_at(repository.all_menus(db), channel.outlet_id)
    names = repository.category_names(db, {menu.category_id for menu in menus if menu.category_id})
    prices = channel_prices(db, channel, menus)
    return [
        MenuPrice(menu.id, menu.name, names.get(menu.category_id or ""), *prices[menu.id])
        for menu in menus
    ]


def _typed(body: SalesChannelPricesIn, menus: list[MenuItem]) -> dict[str, Decimal]:
    sold = {menu.id for menu in menus}
    typed: dict[str, Decimal] = {}
    for line in body.prices:
        if line.menu_id not in sold:
            raise DomainError(messages.MENU_UNKNOWN, field="prices")
        if line.menu_id in typed:
            raise DomainError(messages.MENU_REPEATED, field="prices")
        if line.price is not None:
            typed[line.menu_id] = line.price
    return typed


def _replace(db: Session, channel: SalesChannel, typed: dict[str, Decimal], rows: list[SalesChannelPrice]) -> None:
    """The source's own prices become exactly the typed ones: changed rows updated, new ones added, the rest removed."""
    kept: set[str] = set()
    for row in rows:
        if row.menu_item_id in typed:
            row.price = typed[row.menu_item_id]
            kept.add(row.menu_item_id)
        else:
            db.delete(row)
    for menu_id, price in typed.items():
        if menu_id not in kept:
            db.add(SalesChannelPrice(id=str(uuid.uuid4()), sales_channel_id=channel.id, menu_item_id=menu_id, price=price))


def save_prices(db: Session, user: User, channel_id: str, body: SalesChannelPricesIn) -> SaveResult:
    channel = _priced(db, user, channel_id)
    catalog = repository.all_menus(db)
    typed = _typed(body, repository.sold_at(catalog, channel.outlet_id))
    for field in service.PRICE_SETTINGS:
        setattr(channel, field, getattr(body, field))
    result = service.spread(db, user, channel) if body.all_branches else ONLY_HERE
    db.flush()
    targets = [channel]
    if body.all_branches and not user.locked_outlet_id:
        skipped = {item.outlet_id for item in result.skipped}
        targets += [twin for twin in repository.twins_of(db, channel.master_id, channel.outlet_id) if twin.outlet_id not in skipped]
    rows = repository.custom_rows(db, [target.id for target in targets])
    for target in targets:
        own_rows = [row for row in rows if row.sales_channel_id == target.id]
        if target is channel:
            _replace(db, target, typed, own_rows)
            continue
        # Di cabang lain hanya menu yang dijual di sana yang ikut, supaya harga tidak menempel ke menu yang tidak ada.
        sold = {menu.id for menu in repository.sold_at(catalog, target.outlet_id)}
        _replace(db, target, {menu_id: price for menu_id, price in typed.items() if menu_id in sold}, own_rows)
    service.commit_or_taken(db, channel.label)
    return result
