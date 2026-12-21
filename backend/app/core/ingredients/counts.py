"""The one door for recording a stock count (opname), plus the period helpers the tablet still reads.

A count keeps what was physically there as a snapshot per ingredient and brings each counted balance to that figure;
ingredients that were not counted keep their stock.
"""
from dataclasses import dataclass
from enum import StrEnum
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.orm import Session

from app.core.clock import local_date, today
from app.core.money import decimal_of
from app.core import branch_periods, stock_balances
from app.core.errors import DomainError
from app.core.ingredients import count_drafts, count_requests, messages
from app.models.outlet import Outlet
from app.models.ingredient import INGREDIENT_ADJUSTMENT, OPENING_CAUSE, OPENING_NOTE_PREFIX, Ingredient, IngredientCard, IngredientCount, IngredientCountLine
from app.models.user import User

NOT_FOUND = 404
CONFLICT = 409
LOCK_PREFIX = "ingredient-count:"
SOURCE_WEB = "web"
SOURCE_TABLET = "tablet"


@dataclass(frozen=True)
class CountedLine:
    """One ingredient counted on the sheet and what was physically there."""

    ingredient_id: str
    counted: Decimal


def lock_branch(db: Session, outlet_id: str) -> None:
    """Opname di satu cabang disimpan bergantian sampai commit, supaya dua opname bersamaan tidak membaca saldo yang sama."""
    # Fungsi kunci mengembalikan void yang tidak bisa dibaca driver, jadi yang dibaca hanya angka 1.
    db.execute(text("SELECT 1 FROM pg_advisory_xact_lock(hashtext(:key))"), {"key": LOCK_PREFIX + outlet_id})


def is_opening_marker():
    """Kartu stok awal bukan pergerakan stok: dicap sedetik sebelum periode, jadi bila ikut dihitung ia menggeser hari pergerakan pertama satu hari ke belakang dan periodenya tidak lagi cocok dengan penandanya."""
    return and_(
        IngredientCard.kind == INGREDIENT_ADJUSTMENT,
        IngredientCard.count_id.is_(None),
        or_(IngredientCard.cause == OPENING_CAUSE, IngredientCard.note.like(OPENING_NOTE_PREFIX + "%")),
    )


def first_movement_days(db: Session, outlet_ids: list[str]) -> dict[str, date]:
    """Hari bisnis pergerakan bahan pertama tiap cabang; satu bacaan berurutan per cabang lewat indeks (cabang, waktu) dan berhenti di baris pertama, bukan memindai seluruh kartu.

    Kartu stok awal di kepala urutan hanya ada selama cabang belum menutup periode dan jumlahnya paling banyak sebanyak bahannya (bukan sebanyak datanya),
    jadi tidak dibuatkan indeks parsial: indeks tambahan memperlambat setiap tulis kartu bahan, sedangkan biaya baca ini terbatas.
    """
    found: dict[str, date] = {}
    for outlet_id in outlet_ids:
        day = db.scalar(
            select(IngredientCard.business_day).where(IngredientCard.outlet_id == outlet_id, ~is_opening_marker()).order_by(IngredientCard.created_at, IngredientCard.id).limit(1)
        )
        if day is not None:
            found[outlet_id] = day
    return found


def running_starts(db: Session, outlet_ids: list[str]) -> dict[str, date]:
    """The first day of the period each branch is in now: the day after its last closed period, or the start of the branch period holding its first movement; a branch closed up to today has none.

    One source for every screen that says "periode berjalan": stock opening, goods in, waste, and expenses all start where the branch period starts.
    """
    if not outlet_ids:
        return {}
    last_ends = dict(
        db.execute(select(IngredientCount.outlet_id, func.max(IngredientCount.period_end)).where(IngredientCount.outlet_id.in_(outlet_ids)).group_by(IngredientCount.outlet_id)).all()
    )
    never = [outlet_id for outlet_id in outlet_ids if last_ends.get(outlet_id) is None]
    firsts = first_movement_days(db, never)
    listed = branch_periods.listing(db, list(db.scalars(select(Outlet).where(Outlet.id.in_(never)))), today()) if never else {}
    result: dict[str, date] = {}
    for outlet_id in outlet_ids:
        last_end = last_ends.get(outlet_id)
        if last_end is None:
            first = firsts.get(outlet_id) or today()
            holder = next((period for period in listed.get(outlet_id, []) if period.start <= first <= period.end), None)
            result[outlet_id] = holder.start if holder else first
        elif last_end < today():
            result[outlet_id] = last_end + timedelta(days=1)
    return result


class OpenState(StrEnum):
    RUNNING = "running"
    # Waktu sebelum atau di sela penutupan yang sudah ditampung penutupan sesudahnya; tampil di antara riwayat yang sudah ditutup.
    ABSORBED = "absorbed"


@dataclass(frozen=True)
class OpenPiece:
    """Satu bagian waktu di riwayat opname; end kosong berarti sampai hari ini."""

    start: date
    end: date | None
    state: OpenState
    period_start: date
    period_end: date


def closing_period(db: Session, outlet_id: str) -> tuple[date, date]:
    """Opname boleh kapan saja: mencakup semua yang belum ditutup sampai hari ini; satu aturan untuk web, tablet, dan pengajuan."""
    if db.get(Outlet, outlet_id) is None:
        raise DomainError(messages.OUTLET_NOT_FOUND, status=NOT_FOUND)
    now = today()
    # Cabang yang sudah menutup sampai hari ini baru punya periode lagi mulai besok.
    start = running_starts(db, [outlet_id]).get(outlet_id) or now + timedelta(days=1)
    return start, max(start, now)


def _split(start: date, end: date, periods: list[branch_periods.Period], state: OpenState) -> list[OpenPiece]:
    """Memotong rentang menurut periode cabang yang dikenal; bagian di luar daftar periode tetap satu potong."""
    pieces: list[OpenPiece] = []
    cursor = start
    for period in sorted(periods, key=lambda item: item.start):
        if period.end < cursor or period.start > end:
            continue
        if period.start > cursor:
            pieces.append(OpenPiece(cursor, period.start - timedelta(days=1), state, cursor, period.start - timedelta(days=1)))
        piece_end = min(period.end, end)
        pieces.append(OpenPiece(max(cursor, period.start), piece_end, state, period.start, period.end))
        cursor = piece_end + timedelta(days=1)
    if cursor <= end:
        pieces.append(OpenPiece(cursor, end, state, cursor, end))
    return pieces


def absorbed_pieces(db: Session, outlets: list[Outlet]) -> dict[str, list[OpenPiece]]:
    """Bagian waktu yang tidak pernah ditutup sendiri karena masuk stok awal penutupan sesudahnya: sebelum penutupan pertama dan di sela dua penutupan."""
    ids = [outlet.id for outlet in outlets]
    if not ids:
        return {}
    firsts = first_movement_days(db, ids)
    closed: dict[str, list[tuple[date, date]]] = {}
    for outlet_id, start, end in db.execute(
        select(IngredientCount.outlet_id, IngredientCount.period_start, IngredientCount.period_end).where(IngredientCount.outlet_id.in_(ids)).order_by(IngredientCount.outlet_id, IngredientCount.period_start)
    ).all():
        closed.setdefault(outlet_id, []).append((start, end))
    listed = branch_periods.listing(db, outlets, today())
    result: dict[str, list[OpenPiece]] = {}
    for outlet in outlets:
        counts = closed.get(outlet.id, [])
        first = firsts.get(outlet.id)
        if not counts or first is None:
            continue
        pieces: list[OpenPiece] = []
        cursor = first
        for start, end in counts:
            if cursor < start:
                pieces.extend(_split(cursor, start - timedelta(days=1), listed.get(outlet.id, []), OpenState.ABSORBED))
            cursor = max(cursor, end + timedelta(days=1))
        result[outlet.id] = list(reversed(pieces))
    return result


def open_pieces(db: Session, outlets: list[Outlet]) -> dict[str, list[OpenPiece]]:
    """Waktu yang belum ditutup per cabang: satu periode berjalan sejak penutupan terakhir."""
    now = today()
    starts = running_starts(db, [outlet.id for outlet in outlets])
    listed = branch_periods.listing(db, outlets, now)
    result: dict[str, list[OpenPiece]] = {}
    for outlet in outlets:
        start = starts.get(outlet.id)
        if start is None:
            continue
        current = next((period for period in listed.get(outlet.id, []) if period.start <= now <= period.end), None)
        result[outlet.id] = [OpenPiece(start, None, OpenState.RUNNING, current.start if current else start, current.end if current else now)]
    return result


def last_count_at(db: Session, outlet_id: str) -> datetime | None:
    """Kapan opname terakhir cabang ini disimpan; lembar opname berikutnya menghitung pergerakan sejak saat itu."""
    return db.scalar(select(func.max(IngredientCount.created_at)).where(IngredientCount.outlet_id == outlet_id))


def record(db: Session, user: User, outlet_id: str, note: str | None, lines: list[CountedLine], source: str = SOURCE_WEB) -> IngredientCount:
    """Stok bahan yang dihitung disamakan dengan jumlah fisiknya dan selisihnya dicatat sebagai kartu opname; bahan yang tidak dihitung tidak disentuh."""
    if not lines:
        raise DomainError(messages.NO_COUNT)
    ids = [line.ingredient_id for line in lines]
    if len(ids) != len(set(ids)):
        raise DomainError(messages.DUPLICATE_LINE)
    if db.get(Outlet, outlet_id) is None:
        raise DomainError(messages.OUTLET_NOT_FOUND, status=NOT_FOUND)
    lock_branch(db, outlet_id)
    stock_balances.hold(db, ids)
    # Saldo dibaca ulang sesudah baris dikunci, supaya penjualan yang baru masuk ikut terhitung di selisihnya.
    found = {
        row.id: row
        for row in db.scalars(select(Ingredient).where(Ingredient.id.in_(ids), Ingredient.outlet_id == outlet_id).execution_options(populate_existing=True)).all()
    }
    if len(found) != len(ids):
        raise DomainError(messages.INGREDIENTS_NOT_FOUND, status=NOT_FOUND)

    end = today()
    since = last_count_at(db, outlet_id)
    start = local_date(since) if since else first_movement_days(db, [outlet_id]).get(outlet_id, end)
    count = IngredientCount(outlet_id=outlet_id, period_start=min(start, end), period_end=end, note=(note or "").strip() or None, user_id=user.id, source=source)
    db.add(count)
    # The lines and the adjustment cards both point at the count, and without a flush the order of the inserts is not guaranteed.
    db.flush()

    for line in lines:
        ingredient = found[line.ingredient_id]
        book = decimal_of(ingredient.balance)
        db.add(
            IngredientCountLine(
                count_id=count.id,
                ingredient_id=ingredient.id,
                ingredient_name=ingredient.name,
                unit_id=ingredient.unit_id,
                book_balance=book,
                counted=line.counted,
                value=decimal_of(ingredient.unit_price),
                shrink_tolerance=decimal_of(ingredient.shrink_tolerance),
            )
        )
        if line.counted == book:
            continue
        db.add(
            IngredientCard(
                outlet_id=outlet_id,
                ingredient_id=ingredient.id,
                ingredient_name=ingredient.name,
                kind=INGREDIENT_ADJUSTMENT,
                qty=line.counted - book,
                count_id=count.id,
                user_id=user.id,
            )
        )
    count_requests.settle(db, user, outlet_id, count.id)
    count_drafts.discard(db, outlet_id)
    db.commit()
    return count


def ingredient_total(db: Session, outlet_id: str) -> int:
    """How many active ingredients the branch has: what the confirmation says will start the next period at 0."""
    return db.scalar(select(func.count()).select_from(Ingredient).where(Ingredient.outlet_id == outlet_id, Ingredient.is_active.is_(True))) or 0
