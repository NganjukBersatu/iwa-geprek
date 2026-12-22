"""Database reads for overtime."""
from datetime import date, datetime, timedelta

from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from app.core.clock import as_aware, local_date
from app.models.attendance import PRESENT_STATUSES, Attendance
from app.models.overtime import Overtime
from app.models.schedule import Schedule
from app.models.user import User

ONE_DAY = timedelta(days=1)
# Lembur mengikuti jadwalnya: shift di tanggal itu hilang, lemburnya ikut hilang.
HAS_SHIFT = exists().where(Schedule.user_id == Overtime.user_id, Schedule.date == Overtime.date)
CAME = exists().where(Attendance.user_id == Overtime.user_id, Attendance.date == Overtime.date, Attendance.status.in_(PRESENT_STATUSES))


def lock_user(db: Session, user_id: str) -> None:
    """Holds the person's row until the transaction ends, so two quick taps cannot both pass the checks."""
    db.execute(select(User.id).where(User.id == user_id).with_for_update())


def between(db: Session, user_ids: list[str], first: date, last: date, *, include_missed: bool) -> list[Overtime]:
    """Recorded overtime of the shifts people came to, or with `include_missed` of every shift they hold."""
    return list(
        db.scalars(
            select(Overtime)
            .where(Overtime.user_id.in_(user_ids), Overtime.date >= first, Overtime.date <= last, HAS_SHIFT if include_missed else CAME)
            .order_by(Overtime.start_at.desc())
        ).all()
    )


def in_branch(db: Session, outlet_id: str | None, first: date, last: date) -> list[Overtime]:
    statement = select(Overtime).where(Overtime.date >= first, Overtime.date <= last, HAS_SHIFT)
    if outlet_id:
        statement = statement.where(Overtime.outlet_id == outlet_id)
    return list(db.scalars(statement.order_by(Overtime.start_at)).all())


def overlaps(db: Session, user_id: str, start: datetime, end: datetime) -> bool:
    """True when an entry of this person overlaps the range; an entry still running is open-ended."""
    return (
        db.scalar(
            select(Overtime.id)
            .where(
                Overtime.user_id == user_id,
                HAS_SHIFT,
                Overtime.start_at < end,
                or_(Overtime.end_at.is_(None), Overtime.end_at > start),
            )
            .limit(1)
        )
        is not None
    )


def shifts_reaching(db: Session, user_id: str, day: date) -> list[Schedule]:
    """The person's shifts of that day, and those of the day before that end on it."""
    rows = db.scalars(select(Schedule).where(Schedule.user_id == user_id, Schedule.date.in_((day - ONE_DAY, day)))).all()
    return [row for row in rows if row.date == day or (row.ends_at and local_date(as_aware(row.ends_at)) == day)]


def worked_schedules(db: Session, user_ids: list[str], first: date, last: date) -> list[Schedule]:
    """Schedules of days the people were present on that same shift code."""
    present = exists().where(
        Attendance.user_id == Schedule.user_id,
        Attendance.date == Schedule.date,
        Attendance.shift_code_id == Schedule.shift_code_id,
        Attendance.status.in_(PRESENT_STATUSES),
    )
    return list(
        db.scalars(
            select(Schedule).where(
                Schedule.user_id.in_(user_ids), Schedule.date >= first, Schedule.date <= last, present
            )
        ).all()
    )
