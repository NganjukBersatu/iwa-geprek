"""Builds the categories report: sales and profit per menu category against the period before, per menu for drilling in, and the menu items that did not sell at all."""
from dataclasses import replace
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core import table_export
from app.core.business_days import valid_orders_in
from app.core.errors import DomainError
from app.core.money import ZERO, decimal_of, round_rupiah
from app.core.orders.manual_discount import PURPOSES
from app.core.pricing import price_map
from web.management.reports.common import month_to_date, optional_percent
from web.management.reports.menu import messages
from web.management.reports.menu.categories import repository
from web.management.reports.menu.categories.domain import Categories, CategorySales, DailyMenuSales, DiscountSource, GroupSales, MenuSales, UnsoldMenu
from web.management.reports.menu.sold_orders import orders_without_lines
from web.management.reports.sales.comparison.domain import ComparisonMode
from web.management.reports.sales.comparison.previous_range import previous_range


def _name_of(category: str | None, menu_id: str | None) -> str:
    return category or (messages.NO_CATEGORY if menu_id else messages.DELETED_MENU)


def _profit(revenue, cost, costed_lines: int):
    """Laba dari baris yang modalnya tercatat; None bila tidak ada satu pun, karena nol berarti lain."""
    return decimal_of(revenue) - decimal_of(cost) if costed_lines > 0 else None


def _change(now, before):
    previous = decimal_of(before)
    return optional_percent(decimal_of(now) - previous, previous)


# Ketiga baris selalu ada, supaya makanan + minuman + belum dikelompokkan = total.
MENU_GROUPS = ("food", "drink", None)
# Satu bulan penuh: cukup untuk rekap harian dan jumlah barisnya masih muat di unduhan.
MAX_DAILY_DAYS = 31
SALE_FIGURES = ("qty", "revenue", "full_qty", "full_amount", "discount_qty", "discount_gross", "discount_amount", "discount_net", "free_qty", "free_value")


def _source_label(source: str) -> str:
    fixed = {
        repository.PROMO_SOURCE: messages.DISCOUNT_PROMO,
        repository.PARTNER_SOURCE: messages.DISCOUNT_PARTNER,
        repository.PLATFORM_SOURCE: messages.DISCOUNT_PLATFORM,
    }
    return fixed.get(source) or messages.DISCOUNT_MANUAL.format(purpose=PURPOSES.get(source, source))


def _add(first: DailyMenuSales, second: DailyMenuSales) -> DailyMenuSales:
    return replace(first, name=max(first.name, second.name), **{field: getattr(first, field) + getattr(second, field) for field in SALE_FIGURES})


def _sold_days(db: Session, conditions: tuple) -> tuple[dict[tuple, dict], dict[str, Decimal]]:
    """Per menu its sales per day with cost and line counts, and what each discount source took off.

    Money is rounded once per day, menu and source, so the screen, the downloads and the discount breakdown add up the same figures.
    """
    per_menu: dict[tuple, dict] = {}
    sources: dict[str, Decimal] = {}
    for day, category, menu_id, menu_name, menu_group, source, qty, cost, lines, costed, *by_price, _ in repository.sales_by_category_and_menu(db, conditions):
        full_qty, full_amount, discount_qty, discount_gross, discount_net, free_qty, free_value, partner = by_price
        full = round_rupiah(decimal_of(full_amount))
        gross, net = round_rupiah(decimal_of(discount_gross)), round_rupiah(decimal_of(discount_net))
        free = round_rupiah(decimal_of(free_value))
        sale = DailyMenuSales(
            day=day,
            name=menu_name or messages.DELETED_MENU,
            category=_name_of(category, menu_id),
            menu_group=menu_group,
            qty=int(qty or 0),
            revenue=full + net,
            full_qty=int(full_qty),
            full_amount=full,
            discount_qty=int(discount_qty),
            discount_gross=gross,
            discount_amount=gross - net,
            discount_net=net,
            free_qty=int(free_qty),
            free_value=free,
        )
        taken = gross - net + free
        partner_part = min(round_rupiah(decimal_of(partner)), taken)
        for key, amount in ((repository.PARTNER_SOURCE, partner_part), (source, taken - partner_part)):
            if amount:
                sources[key] = sources.get(key, ZERO) + amount

        entry = per_menu.setdefault((category, menu_group, menu_id or menu_name), {"menu_id": menu_id, "days": {}, "cost": ZERO, "lines": 0, "costed": 0})
        entry["days"][day] = _add(entry["days"][day], sale) if day in entry["days"] else sale
        entry["cost"] += decimal_of(cost)
        entry["lines"] += int(lines or 0)
        entry["costed"] += int(costed or 0)
    return per_menu, sources


def daily_menus(db: Session, start: date | None, end: date | None, outlet_id: str | None) -> list[DailyMenuSales]:
    start, end = month_to_date(start, end)
    if (end - start).days + 1 > MAX_DAILY_DAYS:
        raise DomainError(messages.DAILY_RANGE_TOO_LONG.format(days=MAX_DAILY_DAYS))

    result: list[DailyMenuSales] = []
    per_menu, _ = _sold_days(db, valid_orders_in(start, end, outlet_id))
    for entry in per_menu.values():
        # Satu nama untuk semua hari walaupun menu berganti nama di tengah periode.
        name = max(sale.name for sale in entry["days"].values())
        result.extend(replace(sale, name=name) for sale in entry["days"].values())

    # Baris data ditambah satu baris total per hari dan satu total keseluruhan.
    rows = len(result) + len({row.day for row in result}) + 1
    if rows > table_export.MAX_ROWS:
        raise DomainError(messages.DAILY_TOO_MANY_ROWS.format(rows=rows, limit=table_export.MAX_ROWS))
    return sorted(result, key=lambda row: (row.day, row.category, row.name))


def categories(db: Session, start: date | None, end: date | None, outlet_id: str | None) -> Categories:
    start, end = month_to_date(start, end)
    conditions = valid_orders_in(start, end, outlet_id)
    previous_start, previous_end, _label = previous_range(start, end, ComparisonMode.AUTO, None, None)

    per_category: dict[str, dict] = {}
    menus: list[MenuSales] = []
    sold: set[str] = set()
    per_menu, sources = _sold_days(db, conditions)
    for entry in per_menu.values():
        menu_id, cost, lines, costed = entry["menu_id"], entry["cost"], entry["lines"], entry["costed"]
        sales = list(entry["days"].values())
        first = sales[0]
        figures = {field: sum((getattr(sale, field) for sale in sales), ZERO if isinstance(getattr(first, field), Decimal) else 0) for field in SALE_FIGURES}
        if menu_id:
            sold.add(menu_id)
        tally = per_category.setdefault(first.category, {"qty": 0, "revenue": ZERO, "cost": ZERO, "lines": 0, "costed": 0, "menus": set(), "group": first.menu_group})
        tally["qty"] += figures["qty"]
        tally["revenue"] += figures["revenue"]
        tally["cost"] += cost
        tally["lines"] += lines
        tally["costed"] += costed
        if menu_id:
            tally["menus"].add(menu_id)
        menus.append(
            MenuSales(
                menu_item_id=menu_id,
                name=max(sale.name for sale in sales),
                category=first.category,
                profit=_profit(figures["revenue"], cost, costed),
                cost_complete=costed == lines,
                menu_group=first.menu_group,
                **figures,
            )
        )
    total_revenue = sum((tally["revenue"] for tally in per_category.values()), ZERO)

    previous: dict[str, Decimal] = {}
    previous_menus, _ = _sold_days(db, valid_orders_in(previous_start, previous_end, outlet_id))
    for entry in previous_menus.values():
        for sale in entry["days"].values():
            previous[sale.category] = previous.get(sale.category, ZERO) + sale.revenue
    category_sales = sorted(
        (
            CategorySales(
                category=name,
                qty=tally["qty"],
                revenue=tally["revenue"],
                menu_count=len(tally["menus"]),
                revenue_percent=optional_percent(tally["revenue"], total_revenue) or ZERO,
                profit=_profit(tally["revenue"], tally["cost"], tally["costed"]),
                cost_complete=tally["costed"] == tally["lines"],
                previous_revenue=previous.get(name, ZERO),
                revenue_change_percent=_change(tally["revenue"], previous.get(name, ZERO)),
                menu_group=tally["group"],
            )
            for name, tally in per_category.items()
        ),
        key=lambda sales: sales.revenue,
        reverse=True,
    )

    catalogue = repository.menus_with_category(db)
    unsold = [(menu, category) for menu, category in catalogue if menu.id not in sold]
    prices = price_map(db, outlet_id, [menu for menu, _ in unsold])
    last_sold = repository.last_sold(db, [menu.id for menu, _ in unsold], outlet_id)

    empty_orders, empty_revenue = orders_without_lines(db, conditions)

    return Categories(
        start=start,
        end=end,
        previous_start=previous_start,
        previous_end=previous_end,
        total_qty=sum(sales.qty for sales in category_sales),
        total_revenue=total_revenue,
        sales_total=repository.sales_total(db, conditions),
        previous_total_revenue=sum(previous.values(), ZERO),
        orders_without_lines=empty_orders,
        revenue_without_lines=empty_revenue,
        groups=[
            GroupSales(
                group=group,
                qty=sum(sales.qty for sales in category_sales if sales.menu_group == group),
                revenue=sum((sales.revenue for sales in category_sales if sales.menu_group == group), ZERO),
            )
            for group in MENU_GROUPS
        ],
        discounts=[DiscountSource(_source_label(source), amount) for source, amount in sorted(sources.items(), key=lambda item: -item[1])],
        discount_total=sum(sources.values(), ZERO),
        categories=category_sales,
        menus=sorted(menus, key=lambda row: row.revenue, reverse=True),
        total_menu_count=len(catalogue),
        sold_menu_count=len(sold),
        unsold=[
            UnsoldMenu(
                menu_item_id=menu.id,
                name=menu.name,
                category=category,
                price=prices[menu.id],
                is_available=menu.is_available,
                last_sold_at=last_sold.get(menu.id),
                created_at=menu.created_at,
            )
            for menu, category in unsold
        ],
    )
