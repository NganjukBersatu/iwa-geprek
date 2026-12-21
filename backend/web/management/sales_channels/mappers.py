"""Turns sales sources into their response schema."""
from app.core.http import public_base_url, static_url
from app.core.sorting import RowSorting
from app.models.sales_channel import SalesChannel
from web.management.sales_channels.domain import MenuPrice, SaveResult
from web.management.sales_channels.schemas import MenuPriceOut, PricesSaveOut, SalesChannelOut, SalesChannelSaveOut, SkippedBranchOut

SORTING: RowSorting[SalesChannelOut] = RowSorting(
    keys={
        "label": lambda row: row.label,
        "outlet": lambda row: row.outlet_name,
        "commission": lambda row: row.commission_percent,
        "active": lambda row: row.is_active,
    },
    identity=lambda row: row.id,
)


def sales_channel_out(channel: SalesChannel, outlet_name: str) -> SalesChannelOut:
    return SalesChannelOut(
        id=channel.id,
        outlet_id=channel.outlet_id,
        outlet_name=outlet_name,
        label=channel.label,
        kind=channel.kind,
        commission_percent=channel.commission_percent,
        commission_tax_percent=channel.commission_tax_percent,
        price_markup_kind=channel.price_markup_kind,
        price_markup_percent=channel.price_markup_percent,
        price_markup_amount=channel.price_markup_amount,
        price_rounding=channel.price_rounding,
        fixed_fee=channel.fixed_fee,
        includes_restaurant_tax=channel.includes_restaurant_tax,
        needs_external_ref=channel.needs_external_ref,
        logo_url=static_url(public_base_url(), channel.logo_path),
        position=channel.position,
        is_active=channel.is_active,
    )


def save_out(channel: SalesChannel, result: SaveResult, names: dict[str, str]) -> SalesChannelSaveOut:
    return SalesChannelSaveOut(
        channel=sales_channel_out(channel, names.get(channel.outlet_id, "")),
        branches=result.branches,
        skipped=_skipped(result, names),
    )


def _skipped(result: SaveResult, names: dict[str, str]) -> list[SkippedBranchOut]:
    return [SkippedBranchOut(outlet_name=names.get(item.outlet_id, ""), reason=item.reason) for item in result.skipped]


def saved_prices_out(result: SaveResult, names: dict[str, str]) -> PricesSaveOut:
    return PricesSaveOut(branches=result.branches, skipped=_skipped(result, names))


def menu_price_out(row: MenuPrice) -> MenuPriceOut:
    return MenuPriceOut(
        menu_id=row.menu_id,
        name=row.name,
        category_name=row.category_name,
        branch_price=row.branch_price,
        auto_price=row.auto_price,
        custom_price=row.custom_price,
    )
