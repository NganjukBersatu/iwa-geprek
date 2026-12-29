"""Builds the profit and loss report; rounding matches the legacy /laporan routes."""
from datetime import date

from sqlalchemy.orm import Session

from web.management.reports.common import CENT, from_today, optional_percent
from web.management.reports.sales.profit_loss import repository
from web.management.reports.sales.profit_loss.domain import ProfitLoss


def profit_loss(db: Session, start: date | None, end: date | None, outlet_id: str | None) -> ProfitLoss:
    """Stops at gross profit: revenue less every ingredient that left stock, sold or not, as opening stock plus purchases less closing stock would give."""
    start, end = from_today(start, end)

    revenue, transaction_count = repository.revenue_and_count(db, start, end, outlet_id)
    product_cost, lines, costed = repository.cost_of_goods(db, start, end, outlet_id)
    empty_orders, empty_revenue = repository.orders_without_lines(db, start, end, outlet_id)
    usage = repository.indirect_usage(db, start, end, outlet_id).quantize(CENT)
    waste = repository.waste(db, start, end, outlet_id).quantize(CENT)
    rnd = repository.rnd(db, start, end, outlet_id).quantize(CENT)
    recounted = repository.recount_difference(db, start, end, outlet_id).quantize(CENT)
    difference = repository.count_difference(db, start, end, outlet_id).quantize(CENT)
    cost = product_cost.quantize(CENT) + usage + waste + rnd + difference + recounted
    gross_profit = revenue - cost

    return ProfitLoss(
        start=start,
        end=end,
        revenue=revenue,
        transaction_count=transaction_count,
        cost_of_goods_sold=cost,
        product_cost=product_cost.quantize(CENT),
        cost_complete=costed == lines and empty_orders == 0,
        lines_without_cost=lines - costed,
        orders_without_lines=empty_orders,
        revenue_without_lines=empty_revenue,
        items_without_cost=repository.items_without_cost(db, start, end, outlet_id),
        gross_profit=gross_profit,
        gross_margin_percent=optional_percent(gross_profit, revenue),
        indirect_usage=usage,
        usage_without_price=repository.usage_without_price(db, start, end, outlet_id),
        waste=waste,
        rnd=rnd,
        count_difference=difference,
        recount_difference=recounted,
    )
