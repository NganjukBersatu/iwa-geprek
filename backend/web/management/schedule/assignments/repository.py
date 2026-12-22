"""Database reads for assignments."""
from collections.abc import Collection
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.sorting import SqlSorting
from app.models.attendance import Attendance
from app.models.day_off import DayOff
from app.models.role import Role
from app.models.schedule import Schedule
from app.models.shift_code import ShiftCode
from app.models.user import User


_USER = select(User.username).where(User.id == Schedule.user_id).scalar_subquery()

SORTING = SqlSorting(
    columns={
        "user": _USER,
        "date": Schedule.date,
        "code": select(ShiftCode.code).where(ShiftCode.id == Schedule.shift_code_id).scalar_subquery(),
        "role": select(Role.name).where(Role.id == Schedule.role_id).scalar_subquery(),
        "note": Schedule.note,
    },
    default=(Schedule.date, func.lower(_USER), Schedule.starts_at),
    tiebreak=Schedule.id,
)


def in_range(db: Session, start: date, end: date, outlet_id: str | None, user_id: str | None, sort: str | None) -> list[Schedule]:
    filters = [Schedule.date >= start, Schedule.date <= end]
    if outlet_id:
        filters.append(Schedule.outlet_id == outlet_id)
    if user_id:
        filters.append(Schedule.user_id == user_id)
    return list(db.scalars(select(Schedule).where(*filters).order_by(*SORTING.order_by(sort))).all())


def find(db: Session, schedule_id: str) -> Schedule | None:
    return db.get(Schedule, schedule_id)


def find_code(db: Session, code_id: str) -> ShiftCode | None:
    return db.get(ShiftCode, code_id)


def role_exists(db: Session, role_id: str) -> bool:
    return db.get(Role, role_id) is not None


def same_slot(db: Session, day: date, shift_code_id: str | None, user_id: str) -> Schedule | None:
    return db.scalar(
        select(Schedule).where(Schedule.date == day, Schedule.shift_code_id == shift_code_id, Schedule.user_id == user_id)
    )


def around(db: Session, day: date, user_id: str, except_ids: Collection[str]) -> list[Schedule]:
    """The person's other assignments on the day and the days next to it, since a night shift reaches the next day."""
    return list(
        db.scalars(
            select(Schedule).where(
                Schedule.user_id == user_id,
                Schedule.date >= day - timedelta(days=1),
                Schedule.date <= day + timedelta(days=1),
                Schedule.id.not_in(except_ids),
            )
        ).all()
    )


def works_on(db: Session, day: date, user_id: str, except_id: str) -> bool:
    return db.scalar(select(Schedule.id).where(Schedule.date == day, Schedule.user_id == user_id, Schedule.id != except_id).limit(1)) is not None


def days_off_on(db: Session, day: date, user_id: str) -> list[DayOff]:
    return list(db.scalars(select(DayOff).where(DayOff.date == day, DayOff.user_id == user_id)).all())


def records_of(db: Session, schedule_id: str) -> list[Attendance]:
    return list(db.scalars(select(Attendance).where(Attendance.schedule_id == schedule_id)).all())


def has_clock_in(db: Session, schedule_id: str) -> bool:
    return db.scalar(select(Attendance.id).where(Attendance.schedule_id == schedule_id, Attendance.clock_in_at.is_not(None)).limit(1)) is not None
