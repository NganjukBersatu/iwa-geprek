"""Overtime of one person on one day, recorded or taken back by whoever arranges the schedule."""
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.employee.overtime import repository
from app.employee.overtime.service import record
from app.employee.schedule import messages as schedule_messages
from app.employee.schedule import rules
from app.models.overtime import Overtime
from app.models.user import User
from web.management.schedule.overtime import messages

NOT_FOUND = 404


def in_range(db: Session, start: date | None, end: date | None, outlet_id: str | None) -> list[Overtime]:
    first, last = rules.week_range(start, end)
    return repository.in_branch(db, outlet_id, first, last)


def create(db: Session, locked_outlet_id: str | None, user_id: str, start_at: datetime, end_at: datetime, note: str | None) -> Overtime:
    person = rules.active_user(db, user_id)
    _ensure_in_branch(person, locked_outlet_id)
    return record(db, person.id, person.outlet_id, start_at, end_at, note)


def delete(db: Session, locked_outlet_id: str | None, overtime_id: str) -> None:
    item = db.get(Overtime, overtime_id)
    # Lembur cabang lain dijawab tidak ditemukan bagi akun yang terkunci di satu cabang.
    if item is None or (locked_outlet_id and item.outlet_id != locked_outlet_id):
        raise DomainError(messages.NOT_FOUND, status=NOT_FOUND)
    db.delete(item)
    db.commit()


def _ensure_in_branch(person: User, locked_outlet_id: str | None) -> None:
    if locked_outlet_id and person.outlet_id != locked_outlet_id:
        raise DomainError(schedule_messages.USER_NOT_FOUND, status=NOT_FOUND)
