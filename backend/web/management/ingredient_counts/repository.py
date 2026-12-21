"""Reads and plain writes of closed stock counts; no rule lives here."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.money import decimal_of
from app.models.ingredient import INGREDIENT_ADJUSTMENT, INITIAL_STOCK_CAUSE, OPENING_CAUSE, IngredientCard, IngredientCount, IngredientCountLine
from app.models.user import User
from app.core.branches import branch_filter
from app.core.sorting import SqlSorting


def list_counts(db: Session, outlet_id: str | None, sort: str | None, limit: int, source: str | None = None) -> list[tuple[IngredientCount, str | None, int]]:
    lines = select(IngredientCountLine.count_id, func.count().label("total")).group_by(IngredientCountLine.count_id).subquery()
    user_name = func.coalesce(User.name, User.username)
    sorting = SqlSorting(
        columns={"period": IngredientCount.period_end, "user": user_name, "ingredients": func.coalesce(lines.c.total, 0), "closed_at": IngredientCount.created_at},
        default=(IngredientCount.period_end.desc(), IngredientCount.created_at.desc()),
        tiebreak=IngredientCount.id,
    )
    rows = db.execute(
        select(IngredientCount, func.coalesce(User.name, User.username), func.coalesce(lines.c.total, 0))
        .outerjoin(User, User.id == IngredientCount.user_id)
        .outerjoin(lines, lines.c.count_id == IngredientCount.id)
        .where(*branch_filter(IngredientCount.outlet_id, outlet_id), *([IngredientCount.source == source] if source else []))
        .order_by(*sorting.order_by(sort))
        .limit(limit)
    ).all()
    return [(count, name, total) for count, name, total in rows]


def movements_since(db: Session, outlet_id: str, since: datetime | None, until: datetime | None = None) -> dict[str, dict[str, Decimal]]:
    """Pergerakan per bahan dan jenis sejak opname terakhir (sampai `until` bila diisi), lewat indeks (cabang, waktu dicatat); kartu opname dan stok awal bahan tidak termasuk karena sudah menjadi Stok Awal."""
    opening = IngredientCard.cause.in_((INITIAL_STOCK_CAUSE, OPENING_CAUSE))
    conditions = [IngredientCard.outlet_id == outlet_id, IngredientCard.ingredient_id.is_not(None), IngredientCard.count_id.is_(None), ~func.coalesce(opening, False)]
    if since is not None:
        conditions.append(IngredientCard.created_at > since)
    if until is not None:
        conditions.append(IngredientCard.created_at <= until)
    rows = db.execute(
        select(IngredientCard.ingredient_id, IngredientCard.kind, func.coalesce(func.sum(IngredientCard.qty), 0)).where(*conditions).group_by(IngredientCard.ingredient_id, IngredientCard.kind)
    ).all()
    found: dict[str, dict[str, Decimal]] = {}
    for ingredient_id, kind, qty in rows:
        found.setdefault(ingredient_id, {})[kind] = decimal_of(qty)
    return found


def summary_of(db: Session, count_id: str) -> tuple[IngredientCount, str | None, int] | None:
    total = select(func.count()).select_from(IngredientCountLine).where(IngredientCountLine.count_id == IngredientCount.id).scalar_subquery()
    row = db.execute(
        select(IngredientCount, func.coalesce(User.name, User.username), total)
        .outerjoin(User, User.id == IngredientCount.user_id)
        .where(IngredientCount.id == count_id)
    ).first()
    return (row[0], row[1], row[2]) if row else None


def previous_count_at(db: Session, count: IngredientCount) -> datetime | None:
    """Kapan opname sebelum opname ini disimpan di cabang yang sama."""
    return db.scalar(select(func.max(IngredientCount.created_at)).where(IngredientCount.outlet_id == count.outlet_id, IngredientCount.created_at < count.created_at))


def is_latest(db: Session, count: IngredientCount) -> bool:
    later = select(IngredientCount.id).where(IngredientCount.outlet_id == count.outlet_id, IngredientCount.created_at > count.created_at)
    return not db.scalar(select(later.exists()))


def all_lines(db: Session, count_id: str) -> list[IngredientCountLine]:
    return list(db.scalars(select(IngredientCountLine).where(IngredientCountLine.count_id == count_id).order_by(IngredientCountLine.ingredient_name, IngredientCountLine.id)).all())


def adjustment_cards(db: Session, count_id: str, ingredient_ids: list[str]) -> dict[str, IngredientCard]:
    """Kartu penyesuaian yang lahir dari opname ini, satu per bahan yang selisih."""
    rows = db.scalars(
        select(IngredientCard).where(IngredientCard.count_id == count_id, IngredientCard.ingredient_id.in_(ingredient_ids), IngredientCard.kind == INGREDIENT_ADJUSTMENT, IngredientCard.note.is_(None))
    )
    return {card.ingredient_id: card for card in rows if card.ingredient_id}


def has_reset_cards(db: Session, count_id: str) -> bool:
    """Opname cara lama (tutup periode) meninggalkan kartu reset ke 0 yang bercatatan."""
    return bool(db.scalar(select(select(IngredientCard.id).where(IngredientCard.count_id == count_id, IngredientCard.note.is_not(None)).exists())))


def find(db: Session, count_id: str) -> IngredientCount | None:
    return db.get(IngredientCount, count_id)


def lines_of(db: Session, count_id: str, ingredient_ids: list[str]) -> dict[str, IngredientCountLine]:
    rows = db.scalars(select(IngredientCountLine).where(IngredientCountLine.count_id == count_id, IngredientCountLine.ingredient_id.in_(ingredient_ids)))
    return {line.ingredient_id: line for line in rows if line.ingredient_id}


def delete_count(db: Session, count: IngredientCount) -> None:
    """The adjustment cards born from this count go with it, so the balance returns to what it was before the period was closed."""
    db.execute(delete(IngredientCard).where(IngredientCard.count_id == count.id))
    db.execute(delete(IngredientCountLine).where(IngredientCountLine.count_id == count.id))
    db.delete(count)
