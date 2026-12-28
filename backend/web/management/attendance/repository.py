"""Database reads for the admin's attendance screens."""
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import date

from sqlalchemy import ColumnElement, DateTime, String, cast, delete, exists, func, literal, null, or_, select, union_all, update
from sqlalchemy.orm import Session

from app.core.clock import now, today
from app.core.date_range import range_end, range_start
from app.core.search import contains
from app.models.attendance import PRESENT_STATUSES, Attendance, AttendanceStatus
from app.models.attendance_clock_event import AttendanceClockEvent
from app.models.day_off import DayOff
from app.models.leave_request import LeaveRequest, LeaveStatus
from app.models.outlet import Outlet
from app.models.regular_shift import RegularShift
from app.models.schedule import Schedule
from app.models.shift_code import ShiftCode
from app.models.user import User
from web.management.attendance.domain import AttendanceFilter
from app.core.sorting import SqlSorting


Row = tuple[Attendance, User]


@dataclass(frozen=True)
class PageRows:
    rows: list[Row]
    total: int
    # Id baris yang belum punya catatan, yaitu shift terlewat yang statusnya dibaca dari jadwal dan izin.
    implied: frozenset[str]


def _shared_conditions(model: type[Attendance] | type[Schedule], filter: AttendanceFilter) -> list[ColumnElement[bool]]:
    conditions = []
    if filter.user_id:
        conditions.append(model.user_id == filter.user_id)
    if filter.search:
        conditions.append(or_(contains(User.username, filter.search), contains(User.name, filter.search)))
    if filter.outlet_id:
        conditions.append(model.outlet_id == filter.outlet_id)
    return conditions


def _date_conditions(model: type[Attendance] | type[Schedule], filter: AttendanceFilter) -> list[ColumnElement[bool]]:
    conditions = []
    if filter.start:
        conditions.append(model.date >= filter.start)
    if filter.end:
        conditions.append(model.date <= filter.end)
    return conditions


def _clocked(filter: AttendanceFilter) -> bool:
    return any(getattr(bound, "clock", None) is not None for bound in (filter.start, filter.end))


def _conditions(filter: AttendanceFilter) -> list[ColumnElement[bool]]:
    conditions = _shared_conditions(Attendance, filter)
    if _clocked(filter):
        # Records without a clock-in (leave, sick, absent) have no time of their own, so a time range leaves them out.
        conditions.append(Attendance.clock_in_at.is_not(None))
        if filter.end:
            conditions.append(Attendance.clock_in_at < range_end(filter.end))
        if filter.start:
            conditions.append(func.coalesce(Attendance.clock_out_at, now()) > range_start(filter.start))
    else:
        conditions += _date_conditions(Attendance, filter)
    if filter.status:
        conditions.append(Attendance.status == filter.status)
    if filter.has_photo is not None:
        photo = Attendance.clock_in_photo_path
        conditions.append(photo.is_not(None) if filter.has_photo else photo.is_(None))
    if filter.outside_schedule is not None:
        reason = Attendance.outside_schedule_reason
        conditions.append(reason.is_not(None) if filter.outside_schedule else reason.is_(None))
    return conditions


# Izin yang disetujui menang atas alfa, sama seperti rekap (app/employee/attendance/summary/service.py).
_IMPLIED_STATUS = func.coalesce(
    select(cast(LeaveRequest.type, String))
    .where(
        LeaveRequest.user_id == Schedule.user_id,
        LeaveRequest.status == LeaveStatus.APPROVED,
        LeaveRequest.start_date <= Schedule.date,
        LeaveRequest.end_date >= Schedule.date,
    )
    .order_by(LeaveRequest.created_at)
    .limit(1)
    .correlate(Schedule)
    .scalar_subquery(),
    AttendanceStatus.ABSENT.value,
)


def _implied_conditions(filter: AttendanceFilter) -> list[ColumnElement[bool]] | None:
    """The shifts of earlier days that ended without a record; None when the filter only asks for what a record holds."""
    if _clocked(filter) or filter.has_photo or filter.outside_schedule or filter.status in PRESENT_STATUSES:
        return None
    linked = exists().where(Attendance.schedule_id == Schedule.id)
    same_slot = exists().where(
        Attendance.user_id == Schedule.user_id,
        Attendance.date == Schedule.date,
        Attendance.shift_code_id.is_not_distinct_from(Schedule.shift_code_id),
    )
    conditions = [
        *_shared_conditions(Schedule, filter),
        *_date_conditions(Schedule, filter),
        Schedule.date < today(),
        or_(Schedule.ends_at.is_(None), Schedule.ends_at <= now()),
        ~linked,
        ~same_slot,
    ]
    if filter.status:
        conditions.append(_IMPLIED_STATUS == filter.status.value)
    return conditions


_NAME = func.coalesce(func.nullif(User.name, ""), User.username)


def _code_of(model: type[Attendance] | type[Schedule]) -> ColumnElement[str]:
    return select(ShiftCode.code).where(ShiftCode.id == model.shift_code_id).correlate(model).scalar_subquery()


# Kolom yang sama untuk catatan dan shift terlewat, supaya keduanya bisa diurutkan sebagai satu daftar.
_RECORDED = {
    "id": Attendance.id,
    "name": _NAME,
    "date": Attendance.date,
    "code": _code_of(Attendance),
    "clock_in": Attendance.clock_in_at,
    "clock_out": Attendance.clock_out_at,
    "status": cast(Attendance.status, String),
    "created": Attendance.created_at,
}
_IMPLIED = {
    "id": Schedule.id,
    "name": _NAME,
    "date": Schedule.date,
    "code": _code_of(Schedule),
    "clock_in": cast(null(), DateTime(timezone=True)),
    "clock_out": cast(null(), DateTime(timezone=True)),
    "status": _IMPLIED_STATUS,
    "created": Schedule.created_at,
}


def _sorting(columns: Mapping[str, ColumnElement]) -> SqlSorting:
    return SqlSorting(
        columns={key: columns[key] for key in ("name", "date", "code", "clock_in", "clock_out", "status")},
        default=(columns["date"].desc(), columns["created"].desc()),
        tiebreak=columns["id"],
    )


def page_of(db: Session, filter: AttendanceFilter, sort: str | None, page: int, size: int) -> PageRows:
    arms = [(Attendance, _RECORDED, _conditions(filter), False)]
    implied = _implied_conditions(filter)
    if implied is not None:
        arms.append((Schedule, _IMPLIED, implied, True))
    offset = (page - 1) * size
    total = 0
    tops = []
    for model, columns, conditions, is_implied in arms:
        total += db.scalar(select(func.count()).select_from(model).join(User, model.user_id == User.id).where(*conditions)) or 0
        # Tiap sisi cukup mengirim baris teratasnya, supaya riwayat panjang tidak digabung seluruhnya.
        top = (
            select(*(column.label(key) for key, column in columns.items()), literal(is_implied).label("implied"))
            .select_from(model)
            .join(User, model.user_id == User.id)
            .where(*conditions)
            .order_by(*_sorting(columns).order_by(sort))
            .limit(offset + size)
            .subquery()
        )
        tops.append(select(top))
    merged = union_all(*tops).subquery()
    found = db.execute(select(merged.c.id, merged.c.status, merged.c.implied).order_by(*_sorting(merged.c).order_by(sort)).offset(offset).limit(size)).all()
    records = {record.id: (record, user) for record, user in _records(db, [row.id for row in found if not row.implied])}
    missed = schedules_by_id(db, (row.id for row in found if row.implied))
    rows = [_implied_row(missed[row.id], AttendanceStatus(row.status)) if row.implied else records[row.id] for row in found]
    return PageRows(rows=rows, total=total, implied=frozenset(missed))


def _records(db: Session, ids: list[str]) -> list[Row]:
    if not ids:
        return []
    found = db.execute(select(Attendance, User).join(User, Attendance.user_id == User.id).where(Attendance.id.in_(ids))).all()
    return [(record, user) for record, user in found]


def _implied_row(schedule: Schedule, status: AttendanceStatus) -> Row:
    """A row shaped like a record but never added to the session, so nothing is stored and it follows the schedule."""
    record = Attendance(
        id=schedule.id,
        outlet_id=schedule.outlet_id,
        user_id=schedule.user_id,
        date=schedule.date,
        shift_code_id=schedule.shift_code_id,
        schedule_id=schedule.id,
        status=status,
        created_at=schedule.created_at,
        updated_at=schedule.updated_at,
    )
    return record, schedule.user


def range_of(db: Session, filter: AttendanceFilter) -> list[tuple[Attendance, User]]:
    rows = db.execute(
        select(Attendance, User)
        .join(User, Attendance.user_id == User.id)
        .where(*_conditions(filter))
        .order_by(Attendance.date, Attendance.created_at)
    ).all()
    return [(record, user) for record, user in rows]


def find(db: Session, record_id: str) -> tuple[Attendance, User] | None:
    row = db.execute(select(Attendance, User).join(User, Attendance.user_id == User.id).where(Attendance.id == record_id)).first()
    return (row[0], row[1]) if row else None


def events_by_attendance(db: Session, ids: Iterable[str]) -> dict[str, list[AttendanceClockEvent]]:
    """Kejadian pengiriman semua absen sekaligus, supaya satu halaman tidak membaca satu per satu."""
    wanted = set(ids)
    if not wanted:
        return {}
    grouped: dict[str, list[AttendanceClockEvent]] = defaultdict(list)
    for event in db.scalars(
        select(AttendanceClockEvent)
        .where(AttendanceClockEvent.attendance_id.in_(wanted))
        .order_by(AttendanceClockEvent.submitted_at, AttendanceClockEvent.id)
    ).all():
        grouped[event.attendance_id].append(event)
    return grouped


def delete_events(db: Session, attendance_id: str) -> None:
    db.execute(delete(AttendanceClockEvent).where(AttendanceClockEvent.attendance_id == attendance_id))


def find_user(db: Session, user_id: str) -> User | None:
    return db.get(User, user_id)


def find_slot(db: Session, day: date, shift_code_id: str | None, user_id: str) -> Attendance | None:
    return db.scalar(
        select(Attendance).where(
            Attendance.date == day,
            Attendance.shift_code_id == shift_code_id,
            Attendance.user_id == user_id,
        )
    )


def find_schedule(db: Session, schedule_id: str | None) -> Schedule | None:
    return db.get(Schedule, schedule_id) if schedule_id else None


def find_code(db: Session, code_id: str | None) -> ShiftCode | None:
    return db.get(ShiftCode, code_id) if code_id else None


def find_schedule_id(db: Session, user_id: str, day: date, shift_code_id: str | None) -> str | None:
    return db.scalar(
        select(Schedule.id).where(
            Schedule.user_id == user_id,
            Schedule.date == day,
            Schedule.shift_code_id == shift_code_id,
        )
    )


def schedules_by_id(db: Session, ids: Iterable[str | None]) -> dict[str, Schedule]:
    wanted = {item for item in ids if item}
    if not wanted:
        return {}
    return {schedule.id: schedule for schedule in db.scalars(select(Schedule).where(Schedule.id.in_(wanted))).all()}


def codes_by_id(db: Session, ids: Iterable[str | None]) -> dict[str, ShiftCode]:
    wanted = {item for item in ids if item}
    if not wanted:
        return {}
    return {code.id: code for code in db.scalars(select(ShiftCode).where(ShiftCode.id.in_(wanted))).all()}


def outlets_by_id(db: Session, ids: Iterable[str]) -> dict[str, Outlet]:
    wanted = set(ids)
    if not wanted:
        return {}
    return {outlet.id: outlet for outlet in db.scalars(select(Outlet).where(Outlet.id.in_(wanted))).all()}


def _in_range(statement, model: type[Attendance] | type[Schedule] | type[DayOff], start: date, end: date, outlet_id: str | None, user_ids: Collection[str] | None):
    statement = statement.where(model.date >= start, model.date <= end)
    if outlet_id:
        statement = statement.where(model.outlet_id == outlet_id)
    if user_ids is not None:
        statement = statement.where(model.user_id.in_(user_ids))
    return statement


def records_in(db: Session, start: date, end: date, outlet_id: str | None, user_ids: Collection[str] | None = None, *, lock: bool = False) -> list:
    """Only the columns a removal needs, because a year of a whole branch is many rows."""
    statement = _in_range(
        select(Attendance.id, Attendance.user_id, Attendance.date, Attendance.clock_in_at, Attendance.schedule_id), Attendance, start, end, outlet_id, user_ids
    )
    return list(db.execute(statement.with_for_update() if lock else statement).all())


def schedules_in(db: Session, start: date, end: date, outlet_id: str | None, user_ids: Collection[str] | None = None, *, lock: bool = False) -> list:
    statement = _in_range(select(Schedule.id, Schedule.user_id, Schedule.date), Schedule, start, end, outlet_id, user_ids)
    return list(db.execute(statement.with_for_update() if lock else statement).all())


def days_off_in(db: Session, start: date, end: date, outlet_id: str | None, user_ids: Collection[str] | None = None) -> list:
    return list(db.execute(_in_range(select(DayOff.id, DayOff.user_id, DayOff.date), DayOff, start, end, outlet_id, user_ids)).all())


def users(db: Session, ids: Collection[str]) -> list[User]:
    return list(db.scalars(select(User).where(User.id.in_(ids))).all())


def repeating_users(db: Session, ids: Collection[str]) -> set[str]:
    return set(db.scalars(select(RegularShift.user_id).where(RegularShift.user_id.in_(ids))).all())


def delete_records(db: Session, ids: Collection[str]) -> None:
    """The clock events go first, in the same transaction, because they point at the records."""
    if not ids:
        return
    db.execute(delete(AttendanceClockEvent).where(AttendanceClockEvent.attendance_id.in_(ids)))
    db.execute(delete(Attendance).where(Attendance.id.in_(ids)))


def reopen_schedules(db: Session, ids: Collection[str]) -> None:
    """A kept schedule whose record is removed can be clocked in again."""
    if ids:
        db.execute(update(Schedule).where(Schedule.id.in_(ids)).values(clock_in_used=False))
