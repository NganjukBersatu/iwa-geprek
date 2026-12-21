"""Lonjakan pemakaian bahan tidak langsung: pemakaian per hari antara dua opname dibanding rata-rata beberapa selang sebelumnya."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.money import decimal_of
from app.models.ingredient import INGREDIENT_OUT, IngredientCard, IngredientCount, IngredientCountLine

# Rata-rata dari tiga selang sebelumnya; selang pertama bahan hanya menjadi patokan.
HISTORY = 3
SECONDS_PER_DAY = Decimal(86400)
# Dua opname yang berdekatan dihitung minimal sehari, supaya selang beberapa jam tidak melambungkan angka per hari.
MIN_DAYS = Decimal(1)
RATE_STEP = Decimal("0.001")
PERCENT = Decimal(100)


@dataclass(frozen=True)
class UsageRate:
    per_day: Decimal
    usual: Decimal | None
    spike: bool


@dataclass(frozen=True)
class _Point:
    at: datetime
    revealed: Decimal


def _days(start: datetime, end: datetime) -> Decimal:
    return max(Decimal(str((end - start).total_seconds())) / SECONDS_PER_DAY, MIN_DAYS)


def rates(db: Session, outlet_id: str, until: datetime, limits: dict[str, Decimal | None]) -> dict[str, UsageRate]:
    """Selang terakhir tiap bahan yang dihitung pada opname di `until`; bahan yang belum punya selang sebelumnya tidak dinilai."""
    if not limits:
        return {}
    ids = list(limits)
    order = func.row_number().over(partition_by=IngredientCountLine.ingredient_id, order_by=(IngredientCount.created_at.desc(), IngredientCount.id.desc()))
    ranked = (
        select(IngredientCountLine.ingredient_id, IngredientCount.created_at, IngredientCountLine.book_balance, IngredientCountLine.counted, order.label("rank"))
        .join(IngredientCount, IngredientCount.id == IngredientCountLine.count_id)
        .where(IngredientCount.outlet_id == outlet_id, IngredientCount.created_at <= until, IngredientCountLine.ingredient_id.in_(ids), IngredientCountLine.counted.is_not(None))
        .subquery()
    )
    rows = db.execute(
        select(ranked.c.ingredient_id, ranked.c.created_at, ranked.c.book_balance, ranked.c.counted).where(ranked.c.rank <= HISTORY + 2).order_by(ranked.c.ingredient_id, ranked.c.created_at)
    ).all()
    points: dict[str, list[_Point]] = {}
    for ingredient_id, at, book, counted in rows:
        points.setdefault(ingredient_id, []).append(_Point(at, decimal_of(book) - decimal_of(counted)))
    oldest = min((series[0].at for series in points.values()), default=None)
    if oldest is None:
        return {}
    # Pemakaian yang sempat dicatat manual (tablet) ikut dihitung, karena sudah mengurangi stok sistem sebelum opname.
    outs = db.execute(
        select(IngredientCard.ingredient_id, IngredientCard.created_at, IngredientCard.qty).where(
            IngredientCard.outlet_id == outlet_id,
            IngredientCard.ingredient_id.in_(ids),
            IngredientCard.kind == INGREDIENT_OUT,
            IngredientCard.order_id.is_(None),
            IngredientCard.created_at > oldest,
            IngredientCard.created_at <= until,
        )
    ).all()
    found: dict[str, UsageRate] = {}
    for ingredient_id, series in points.items():
        if len(series) < 2 or series[-1].at != until:
            continue
        per_day: list[Decimal] = []
        for before, after in zip(series, series[1:]):
            recorded = sum((-decimal_of(qty) for owner, at, qty in outs if owner == ingredient_id and before.at < at <= after.at), Decimal(0))
            per_day.append(((after.revealed + recorded) / _days(before.at, after.at)).quantize(RATE_STEP))
        latest, history = per_day[-1], per_day[-1 - HISTORY : -1]
        usual = (sum(history, Decimal(0)) / len(history)).quantize(RATE_STEP) if history else None
        limit = limits[ingredient_id]
        spike = limit is not None and usual is not None and usual > 0 and latest * PERCENT > usual * (PERCENT + limit)
        found[ingredient_id] = UsageRate(latest, usual, spike)
    return found
