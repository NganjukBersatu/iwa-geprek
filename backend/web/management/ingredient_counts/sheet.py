"""Lembar opname: stok tiap bahan cabang sejak opname terakhirnya sampai saat ini."""
from dataclasses import replace
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.clock import local_date, today
from app.core.ingredients import counts, usage_spikes
from app.core.money import decimal_of
from app.models.ingredient import IngredientCount
from web.management.ingredient_counts import repository
from web.management.reports.inventory.ingredient_stock import repository as stock_repository
from web.management.reports.inventory.ingredient_stock import service as stock
from web.management.reports.inventory.ingredient_stock.domain import ReplacementStatus, StockReport


def live_sheet(db: Session, outlet_id: str) -> StockReport:
    """Stok Akhir adalah saldo bahan sekarang; Stok Awal adalah saldo sesudah opname terakhir ditambah stok awal bahan yang diisi sesudahnya."""
    since = counts.last_count_at(db, outlet_id)
    moved = repository.movements_since(db, outlet_id, since)
    rows = []
    for ingredient, category, unit in stock_repository.ingredients_by_category(db, outlet_id):
        by_kind = moved.get(ingredient.id, {})
        opening = decimal_of(ingredient.balance) - sum(by_kind.values(), Decimal(0))
        # Bahan nonaktif tanpa stok dan tanpa pergerakan hanya memenuhi tabel.
        if not ingredient.is_active and opening == 0 and not by_kind:
            continue
        rows.append(
            stock.stock_row(
                ingredient_id=ingredient.id,
                name=ingredient.name,
                category=category,
                unit=unit or "",
                indirect=ingredient.is_indirect,
                unit_price=decimal_of(ingredient.unit_price),
                tolerance=decimal_of(ingredient.shrink_tolerance),
                opening=opening,
                by_kind=by_kind,
                counted=None,
            )
        )
    end = today()
    return StockReport(
        start=local_date(since) if since else end,
        end=end,
        count_id=None,
        total_replacement=None,
        total_tolerated_value=None,
        check_count=sum(1 for row in rows if row.replacement_status == ReplacementStatus.CHECK),
        rows=rows,
    )


def count_sheet(db: Session, count: IngredientCount) -> StockReport:
    """Lembar opname tersimpan: bahan yang dihitung, pergerakannya sejak opname sebelumnya, Stok Akhir saat disimpan, dan jumlah fisiknya."""
    since = repository.previous_count_at(db, count)
    moved = repository.movements_since(db, count.outlet_id, since, count.created_at)
    known = {ingredient.id: (category, unit, ingredient.is_indirect, ingredient.usage_spike_limit) for ingredient, category, unit in stock_repository.ingredients_by_category(db, count.outlet_id)}
    rows = []
    for line in repository.all_lines(db, count.id):
        by_kind = moved.get(line.ingredient_id or "", {})
        category, unit, indirect, _limit = known.get(line.ingredient_id or "", (None, "", False, None))
        rows.append(
            stock.stock_row(
                ingredient_id=line.ingredient_id or line.id,
                name=line.ingredient_name,
                category=category,
                unit=unit or "",
                indirect=indirect,
                unit_price=decimal_of(line.value),
                tolerance=decimal_of(line.shrink_tolerance),
                opening=decimal_of(line.book_balance) - sum(by_kind.values(), Decimal(0)),
                by_kind=by_kind,
                counted=decimal_of(line.counted),
            )
        )
    limits = {ingredient_id: limit for ingredient_id, (_category, _unit, indirect, limit) in known.items() if indirect}
    found = usage_spikes.rates(db, count.outlet_id, count.created_at, {row.ingredient_id: limits[row.ingredient_id] for row in rows if row.ingredient_id in limits})
    rows = [replace(row, usage_per_day=rate.per_day, usual_per_day=rate.usual, usage_spike=rate.spike) if (rate := found.get(row.ingredient_id)) else row for row in rows]
    return StockReport(
        start=local_date(since) if since else local_date(count.created_at),
        end=local_date(count.created_at),
        count_id=count.id,
        total_replacement=None,
        total_tolerated_value=None,
        check_count=sum(1 for row in rows if row.replacement_status == ReplacementStatus.CHECK),
        rows=rows,
    )
