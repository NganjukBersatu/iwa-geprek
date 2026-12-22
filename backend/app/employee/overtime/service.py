"""Recording unplanned overtime, and reading everything a person has counted."""
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.core.clock import as_aware, local_date
from app.core.errors import DomainError
from app.core.period import month_bounds
from app.employee.overtime import ledger, messages, repository
from app.employee.schedule.assignment import distance_from_shift
from app.models.overtime import Overtime
from app.models.user import User

CONFLICT = 409
UNPROCESSABLE = 422


def record_unplanned(db: Session, user: User, start_at: datetime, end_at: datetime, note: str) -> Overtime:
    """Overtime an employee records for themselves; the reason is required."""
    if not user.working_outlet_id:
        raise DomainError(messages.NO_BRANCH)
    if not note.strip():
        raise DomainError(messages.NOTE_REQUIRED, status=UNPROCESSABLE)
    return record(db, user.id, user.working_outlet_id, start_at, end_at, note)


def record(db: Session, user_id: str, outlet_id: str | None, start_at: datetime, end_at: datetime, note: str | None) -> Overtime:
    """The rules every overtime entry keeps, whoever records it."""
    if not outlet_id:
        raise DomainError(messages.NO_BRANCH)
    start_at, end_at = as_aware(start_at), as_aware(end_at)
    if end_at <= start_at:
        raise DomainError(messages.END_BEFORE_START, status=UNPROCESSABLE)
    repository.lock_user(db, user_id)
    shifts = repository.shifts_reaching(db, user_id, local_date(start_at))
    if not shifts:
        raise DomainError(messages.NO_SHIFT, status=CONFLICT)
    # Tanggal lembur adalah tanggal shiftnya, juga saat lemburnya sudah lewat tengah malam.
    day = min(shifts, key=lambda shift: distance_from_shift((start_at, end_at), shift)).date
    if repository.overlaps(db, user_id, start_at, end_at):
        raise DomainError(messages.OVERLAPS, status=CONFLICT)

    item = Overtime(outlet_id=outlet_id, user_id=user_id, date=day, start_at=start_at, end_at=end_at, note=(note or "").strip() or None)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def history(db: Session, user: User, month_start: date) -> list[ledger.Entry]:
    first, last = month_bounds(month_start)
    # Lembur yang baru diset tetap terlihat sebelum orangnya absen, supaya tidak dicatat dua kali.
    return ledger.month_entries_many(db, [user.id], first, last, include_missed=True)[user.id]
