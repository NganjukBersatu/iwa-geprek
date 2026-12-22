"""Reads and set-based writes behind regular shifts."""
from collections.abc import Collection
from datetime import date

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models.attendance import Attendance
from app.models.day_off import DayOff
from app.models.regular_shift import RegularShift
from app.models.schedule import Schedule
from app.models.shift_code import ShiftCode
from app.models.user import User


def lock_people(db: Session, user_ids: Collection[str]) -> list[User]:
    """Locked in one order, so two saves for overlapping groups wait instead of blocking each other."""
    statement = select(User).where(User.id.in_(user_ids)).order_by(User.id).with_for_update(key_share=True, of=User)
    return list(db.scalars(statement.execution_options(populate_existing=True)).all())


def lock_people_to_fill(db: Session, through: date, limit: int) -> list[User]:
    """People whose schedule ends too soon; ones being saved or filled elsewhere are left for the next round."""
    statement = (
        select(User)
        .join(RegularShift, RegularShift.user_id == User.id)
        .where(RegularShift.filled_through < through, User.is_active.is_(True))
        .order_by(User.id)
        .limit(limit)
        .with_for_update(key_share=True, of=User, skip_locked=True)
    )
    return list(db.scalars(statement.execution_options(populate_existing=True)).all())


def rules_of(db: Session, user_ids: Collection[str]) -> dict[str, RegularShift]:
    statement = select(RegularShift).where(RegularShift.user_id.in_(user_ids)).execution_options(populate_existing=True)
    return {rule.user_id: rule for rule in db.scalars(statement).all()}


def rules_in(db: Session, outlet_id: str | None) -> list[RegularShift]:
    statement = select(RegularShift).join(User, User.id == RegularShift.user_id).where(User.is_active.is_(True))
    if outlet_id:
        statement = statement.where(User.outlet_id == outlet_id)
    return list(db.scalars(statement.order_by(RegularShift.user_id)).all())


def codes(db: Session, code_ids: Collection[str]) -> list[ShiftCode]:
    return list(db.scalars(select(ShiftCode).where(ShiftCode.id.in_(code_ids)).order_by(ShiftCode.start_clock, ShiftCode.id)).all())


def schedules_between(db: Session, user_ids: Collection[str], first: date, last: date) -> list[Schedule]:
    return list(db.scalars(select(Schedule).where(Schedule.user_id.in_(user_ids), Schedule.date >= first, Schedule.date <= last)).all())


def days_off_between(db: Session, user_ids: Collection[str], first: date, last: date) -> list[DayOff]:
    return list(db.scalars(select(DayOff).where(DayOff.user_id.in_(user_ids), DayOff.date >= first, DayOff.date <= last)).all())


def attended_days(db: Session, user_ids: Collection[str], first: date) -> set[tuple[str, date]]:
    rows = db.execute(select(Attendance.user_id, Attendance.date).where(Attendance.user_id.in_(user_ids), Attendance.date >= first)).all()
    return {(user_id, day) for user_id, day in rows}


def remove(db: Session, schedule_ids: Collection[str], day_off_ids: Collection[str]) -> None:
    if schedule_ids:
        db.execute(delete(Schedule).where(Schedule.id.in_(schedule_ids)).execution_options(synchronize_session="fetch"))
    if day_off_ids:
        db.execute(delete(DayOff).where(DayOff.id.in_(day_off_ids)).execution_options(synchronize_session="fetch"))


def set_role_ahead(db: Session, user_id: str, after: date, role_id: str | None) -> None:
    db.execute(update(Schedule).where(Schedule.user_id == user_id, Schedule.date > after, Schedule.is_regular.is_(True)).values(role_id=role_id))
