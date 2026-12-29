"""Ingredient stock per period: opening, movements, closing, and the shrinkage a closed count reveals."""
from dataclasses import replace
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.ingredients import usage_spikes
from app.core.money import ZERO, decimal_of
from app.core import stock_balances
from app.core.sorting import RowSorting
from app.models.ingredient import (
    INGREDIENT_ADJUSTMENT,
    INGREDIENT_IN,
    INGREDIENT_OUT,
    INGREDIENT_RND,
    INGREDIENT_WASTE,
    Ingredient,
    IngredientCount,
    IngredientCountLine,
)
from web.management.reports.common import CENT
from web.management.reports.inventory import movements
from web.management.reports.inventory.constants import QTY
from web.management.reports.inventory.ingredient_stock import repository
from web.management.reports.inventory.ingredient_stock.domain import REPLACEMENT_ORDER, ReplacementStatus, StockReport, StockRow

SORTING: RowSorting[StockRow] = RowSorting(
    keys={
        "name": lambda row: row.name,
        "unit": lambda row: row.unit,
        "unit_price": lambda row: row.unit_price,
        "opening": lambda row: row.opening_stock,
        "purchased": lambda row: row.purchased,
        # Stok di lembar opname: stok awal ditambah barang masuk.
        "stock": lambda row: row.opening_stock + row.purchased,
        "used": lambda row: row.used,
        "wasted": lambda row: row.wasted,
        "rnd": lambda row: row.rnd,
        "adjustment": lambda row: row.adjustment,
        "closing": lambda row: row.closing_stock,
        "book_stock": lambda row: row.book_stock,
        "counted": lambda row: row.counted,
        "difference": lambda row: row.difference,
        "shrink_percent": lambda row: row.shrink_percent,
        "book_value": lambda row: row.book_value,
        "counted_value": lambda row: row.counted_value,
        "difference_value": lambda row: row.difference_value,
        "tolerance": lambda row: row.shrink_tolerance,
        "status": lambda row: REPLACEMENT_ORDER.index(row.replacement_status),
    },
    identity=lambda row: row.ingredient_id,
)


def sorted_report(report: StockReport, sort: str | None) -> StockReport:
    return replace(report, rows=SORTING.apply(report.rows, sort))


def stock_row(
    *,
    ingredient_id: str,
    name: str,
    category: str | None,
    unit: str,
    indirect: bool,
    unit_price: Decimal,
    tolerance: Decimal,
    opening: Decimal,
    by_kind: dict[str, Decimal],
    counted: Decimal | None,
    book: Decimal | None = None,
) -> StockRow:
    """One row from raw figures; reducing movements are stored negative and shown positive.

    `book` is the system stock at the moment of the count, when the period runs on past it; the count is held against that, not the closing stock.
    """
    purchased = by_kind.get(INGREDIENT_IN, ZERO)
    used = -by_kind.get(INGREDIENT_OUT, ZERO)
    wasted = -by_kind.get(INGREDIENT_WASTE, ZERO)
    rnd = -by_kind.get(INGREDIENT_RND, ZERO)
    adjustment = by_kind.get(INGREDIENT_ADJUSTMENT, ZERO)
    closing = opening + purchased - used - wasted - rnd + adjustment
    compared = closing if book is None else book
    book_value = (compared * unit_price).quantize(CENT)

    difference = shrink_percent = counted_value = difference_value = None
    if compared < 0:
        # A negative book balance is a wrong recipe or a missed purchase, not shrinkage.
        status = ReplacementStatus.CHECK
    elif counted is None:
        status = ReplacementStatus.UNCOUNTED
    else:
        difference = (counted - compared).quantize(QTY)
        counted_value = (counted * unit_price).quantize(CENT)
        difference_value = ((compared - counted) * unit_price).quantize(CENT)
        available = opening + purchased
        if indirect and counted < compared:
            status = ReplacementStatus.USED
        elif available > 0:
            shrink_percent = ((compared - counted) / available * 100).quantize(CENT)
            status = ReplacementStatus.REPLACE if shrink_percent > tolerance else ReplacementStatus.TOLERATED
        else:
            status = ReplacementStatus.TOLERATED

    return StockRow(
        ingredient_id=ingredient_id,
        name=name,
        category=category,
        unit=unit,
        indirect=indirect,
        unit_price=unit_price,
        opening_stock=opening.quantize(QTY),
        purchased=purchased.quantize(QTY),
        used=used.quantize(QTY),
        wasted=wasted.quantize(QTY),
        rnd=rnd.quantize(QTY),
        adjustment=adjustment.quantize(QTY),
        closing_stock=closing.quantize(QTY),
        book_stock=compared.quantize(QTY),
        counted=counted,
        difference=difference,
        shrink_percent=shrink_percent,
        book_value=book_value,
        counted_value=counted_value,
        difference_value=difference_value,
        shrink_tolerance=tolerance,
        replacement_status=status,
    )


def _with_usage_rates(db: Session, counts: list[IngredientCount], rows: list[StockRow], ingredients: dict[str, Ingredient]) -> list[StockRow]:
    """Use per day for indirect ingredients at the count of their branch; one read per count, so as many as branches."""
    found: dict[str, usage_spikes.UsageRate] = {}
    for count in counts:
        limits = {row.ingredient_id: ingredients[row.ingredient_id].usage_spike_limit for row in rows if row.indirect and row.counted is not None and ingredients[row.ingredient_id].outlet_id == count.outlet_id}
        found.update(usage_spikes.rates(db, count.outlet_id, count.created_at, limits))
    return [replace(row, usage_per_day=rate.per_day, usual_per_day=rate.usual, usage_spike=rate.spike) if (rate := found.get(row.ingredient_id)) else row for row in rows]


def stock_report(db: Session, outlet_id: str | None, start: date, end: date) -> StockReport:
    """The opening stock is the card balance before `start`, so every period begins where the previous one ended.

    The last count saved inside the period, per branch, gives the physical figures, held against the system stock at that moment.
    The adjustment a count wrote stays in the movements, so the closing stock is what the ingredient list shows at the end of the period.
    """
    ingredients = repository.ingredients_by_category(db, outlet_id)
    openings = stock_balances.balances_before(db, outlet_id, start)
    period_movements = movements.movements_by_kind(db, outlet_id, start, end)

    counts = repository.counts_for_period(db, outlet_id, start, end)
    count_id = ",".join(count.id for count in counts) or None
    snapshots: dict[str, IngredientCountLine] = {}
    lines = repository.count_lines(db, [count.id for count in counts])
    for count in counts:
        for line in lines:
            if line.count_id == count.id and line.ingredient_id:
                snapshots[line.ingredient_id] = line

    rows: list[StockRow] = []
    for ingredient, category, unit in ingredients:
        opening = openings.get(ingredient.id, ZERO)
        by_kind = period_movements.get(ingredient.id, {})
        snapshot = snapshots.get(ingredient.id)
        # An inactive ingredient with no figure in the period only fills the table.
        if not ingredient.is_active and opening == 0 and not by_kind and snapshot is None:
            continue
        rows.append(
            stock_row(
                ingredient_id=ingredient.id,
                name=ingredient.name,
                category=category,
                unit=unit or "",
                indirect=ingredient.is_indirect,
                unit_price=Decimal(str(snapshot.value)) if snapshot else decimal_of(ingredient.unit_price),
                tolerance=(
                    Decimal(str(snapshot.shrink_tolerance)) if snapshot else decimal_of(ingredient.shrink_tolerance)
                ),
                opening=opening,
                by_kind=by_kind,
                counted=Decimal(str(snapshot.counted)) if snapshot else None,
                book=decimal_of(snapshot.book_balance) if snapshot else None,
            )
        )
    rows = _with_usage_rates(db, counts, rows, {ingredient.id: ingredient for ingredient, _category, _unit in ingredients})

    total_replacement = total_tolerated = None
    if count_id is not None:
        total_replacement = sum(
            (row.difference_value for row in rows if row.replacement_status == ReplacementStatus.REPLACE), ZERO
        ).quantize(CENT)
        total_tolerated = sum(
            (row.difference_value for row in rows if row.replacement_status == ReplacementStatus.TOLERATED), ZERO
        ).quantize(CENT)

    return StockReport(
        start=start,
        end=end,
        count_id=count_id,
        total_replacement=total_replacement,
        total_tolerated_value=total_tolerated,
        check_count=sum(1 for row in rows if row.replacement_status == ReplacementStatus.CHECK),
        rows=rows,
    )
