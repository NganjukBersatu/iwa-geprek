"""Database reads for scheduling one person over a date range."""
from collections.abc import Collection
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.attendance import Attendance
from app.models.day_off import DayOff
from app.models.role import Role
from app.models.schedule import Schedule
from app.models.shift_code import ShiftCode
from app.models.user import User


def lock_person(db: Session, user_id: str) -> None:
    """Two saves for the same person wait for each other; rows that only point at the person are not held up."""
    db.execute(select(User.id).where(User.id == user_id).with_for_update(key_share=True))


def assignments_on(db: Session, user_id: str, days: Collection[date], *, lock: bool) -> list[Schedule]:
    statement = select(Schedule).where(Schedule.user_id == user_id, Schedule.date.in_(days)).order_by(Schedule.date, Schedule.id)
    if lock:
        statement = statement.with_for_update().execution_options(populate_existing=True)
    return list(db.scalars(statement).all())


def days_off_on(db: Session, user_id: str, days: Collection[date]) -> list[DayOff]:
    return list(db.scalars(select(DayOff).where(DayOff.user_id == user_id, DayOff.date.in_(days)).order_by(DayOff.date, DayOff.id)).all())


def attended_days(db: Session, user_id: str, days: Collection[date]) -> set[date]:
    return set(db.scalars(select(Attendance.date).where(Attendance.user_id == user_id, Attendance.date.in_(days))).all())


def codes_by_id(db: Session, ids: Collection[str]) -> dict[str, ShiftCode]:
    return {code.id: code for code in db.scalars(select(ShiftCode).where(ShiftCode.id.in_(ids))).all()}


def role_exists(db: Session, role_id: str) -> bool:
    return db.get(Role, role_id) is not None
