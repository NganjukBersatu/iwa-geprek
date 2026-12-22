"""Assignments on the schedule board: who works which code on which day, arranged by people holding jadwal.kelola."""
import uuid
from collections.abc import Collection
from datetime import date

from sqlalchemy.orm import Session

from app.core.clock import now
from app.core.errors import DomainError
from app.employee.attendance.status_rules import refresh_status
from app.employee.schedule import rules
from app.employee.schedule.assignment import overlaps, stored_window, work_window
from app.models.day_off import DayOff
from app.models.schedule import Schedule
from web.management.schedule.assignments import messages, repository
from web.management.schedule.assignments.domain import AssignmentChanges, AssignmentDraft

NOT_FOUND = 404
CONFLICT = 409


def list_assignments(
    db: Session, start: date | None, end: date | None, outlet_id: str | None, user_id: str | None, sort: str | None
) -> list[Schedule]:
    first, last = rules.week_range(start, end)
    return repository.in_range(db, first, last, outlet_id, user_id, sort)


def get(db: Session, outlet_id: str | None, schedule_id: str) -> Schedule:
    """One assignment; another branch's answers as missing, so its existence is not revealed."""
    return _schedule(db, schedule_id, outlet_id)


def create(db: Session, outlet_id: str, draft: AssignmentDraft) -> Schedule:
    """The branch is the one being managed, not the person's own placement, so someone can be lent to another branch."""
    rules.active_user(db, draft.user_id)
    if not draft.shift_code_id:
        raise DomainError(messages.CODE_REQUIRED)
    _ensure_work_code(db, draft.shift_code_id, outlet_id)
    _ensure_free_slot(db, draft.date, draft.shift_code_id, draft.user_id)
    _ensure_no_overlap(db, draft.date, draft.shift_code_id, draft.user_id)
    rules.ensure_not_day_off(db, draft.date, draft.user_id)
    _ensure_role(db, draft.role_id)
    current = now()
    schedule = Schedule(
        id=str(uuid.uuid4()),
        outlet_id=outlet_id,
        date=draft.date,
        user_id=draft.user_id,
        note=_note(draft.note),
        role_id=draft.role_id,
        shift_code_id=draft.shift_code_id,
        created_at=current,
        updated_at=current,
    )
    _apply_window(db, schedule)
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return schedule


def update(db: Session, locked_outlet_id: str | None, schedule_id: str, changes: AssignmentChanges) -> Schedule:
    schedule = _schedule(db, schedule_id, locked_outlet_id)
    values = changes.values
    day = values.get("date") or schedule.date
    code_id = values["shift_code_id"] if "shift_code_id" in values else schedule.shift_code_id
    user_id = values.get("user_id") or schedule.user_id
    if user_id != schedule.user_id:
        rules.active_user(db, user_id)
    moved = day != schedule.date or user_id != schedule.user_id
    if moved:
        _ensure_not_attended(db, schedule)
    _ensure_free_slot(db, day, code_id, user_id, except_id=schedule.id)
    # Tabrakan lama tidak menghalangi perubahan peran atau catatan.
    if moved or code_id != schedule.shift_code_id:
        _ensure_no_overlap(db, day, code_id, user_id, except_ids=(schedule.id,))
    if moved:
        rules.ensure_not_day_off(db, day, user_id)
    if "shift_code_id" in values:
        _ensure_work_code(db, values["shift_code_id"], schedule.outlet_id)
        schedule.shift_code_id = values["shift_code_id"]
    if "role_id" in values:
        _ensure_role(db, values["role_id"])
        schedule.role_id = values["role_id"]
    schedule.date = day
    schedule.user_id = user_id
    if "note" in values:
        schedule.note = _note(values["note"])
    schedule.updated_at = now()
    schedule.is_regular = False
    _apply_window(db, schedule)
    if "shift_code_id" in values:
        # Catatan absen ikut kode barunya, supaya rekap tidak menghitung hadir sekaligus alfa.
        for record in repository.records_of(db, schedule.id):
            record.shift_code_id = schedule.shift_code_id
            refresh_status(db, record)
    db.commit()
    db.refresh(schedule)
    return schedule


def delete(db: Session, locked_outlet_id: str | None, schedule_id: str) -> None:
    db.delete(_schedule(db, schedule_id, locked_outlet_id))
    db.commit()


def hand_over(db: Session, locked_outlet_id: str | None, schedule_id: str, user_id: str | None, day: date | None) -> Schedule:
    """Gives the shift to another person or date; a day off found there is traded back for it."""
    schedule = _schedule(db, schedule_id, locked_outlet_id)
    receiver = rules.active_user(db, user_id or schedule.user_id)
    if user_id and receiver.outlet_id != schedule.outlet_id:
        raise DomainError(messages.OTHER_BRANCH.format(username=receiver.username))
    target = day or schedule.date
    _trade_day_off(db, receiver.id, target, freed=schedule)
    # Semua pemeriksaan pindah ada di update, yang juga menyimpan seluruh transaksinya.
    return update(db, locked_outlet_id, schedule_id, AssignmentChanges({"user_id": receiver.id, "date": target}))


def swap(db: Session, locked_outlet_id: str | None, first_id: str, second_id: str) -> tuple[Schedule, Schedule]:
    """The people trade places while each slot keeps its date and code, so no slot is ever empty midway."""
    if first_id == second_id:
        raise DomainError(messages.SWAP_SAME_SCHEDULE)
    first = _schedule(db, first_id, locked_outlet_id)
    second = _schedule(db, second_id, locked_outlet_id)
    if first.user_id == second.user_id:
        raise DomainError(messages.SWAP_SAME_PERSON)
    _ensure_not_attended(db, first)
    _ensure_not_attended(db, second)
    _ensure_free_slot(db, first.date, first.shift_code_id, second.user_id, except_id=first.id)
    _ensure_free_slot(db, second.date, second.shift_code_id, first.user_id, except_id=second.id)
    swapped = (first.id, second.id)
    _ensure_no_overlap(db, first.date, first.shift_code_id, second.user_id, except_ids=swapped)
    _ensure_no_overlap(db, second.date, second.shift_code_id, first.user_id, except_ids=swapped)
    _trade_day_off(db, second.user_id, first.date, freed=second)
    _trade_day_off(db, first.user_id, second.date, freed=first)

    first_name, second_name = first.user.username, second.user.username
    first.user_id, second.user_id = second.user_id, first.user_id
    # The note tells whoever reads the board later why the name differs from the one arranged.
    first.note = messages.SWAP_NOTE.format(incoming=second_name, outgoing=first_name)
    second.note = messages.SWAP_NOTE.format(incoming=first_name, outgoing=second_name)
    current = now()
    for schedule in (first, second):
        schedule.updated_at = current
        schedule.is_regular = False
        _apply_window(db, schedule)
    db.commit()
    db.refresh(first)
    db.refresh(second)
    return first, second


def _trade_day_off(db: Session, user_id: str, day: date, freed: Schedule) -> None:
    """Gives up a person's day off on the day they take a shift; whoever is freed of their own shift gets it on that day instead."""
    traded = repository.days_off_on(db, day, user_id)
    if not traded:
        return
    for day_off in traded:
        db.delete(day_off)
    if not repository.works_on(db, freed.date, freed.user_id, except_id=freed.id):
        db.add(DayOff(id=str(uuid.uuid4()), outlet_id=freed.outlet_id, date=freed.date, user_id=freed.user_id, shift_code_id=traded[0].shift_code_id))
    db.flush()


def _schedule(db: Session, schedule_id: str, locked_outlet_id: str | None) -> Schedule:
    schedule = repository.find(db, schedule_id)
    # Another branch's assignment answers as missing for someone bound to one branch.
    if schedule is None or (locked_outlet_id and schedule.outlet_id != locked_outlet_id):
        raise DomainError(messages.NOT_FOUND, status=NOT_FOUND)
    return schedule


def _ensure_work_code(db: Session, code_id: str | None, outlet_id: str) -> None:
    if not code_id:
        return
    code = repository.find_code(db, code_id)
    if code is None or code.outlet_id != outlet_id:
        raise DomainError(messages.CODE_NOT_IN_BRANCH, status=NOT_FOUND)
    if code.is_day_off:
        raise DomainError(messages.CODE_IS_DAY_OFF.format(code=code.code))


def _ensure_free_slot(db: Session, day: date, code_id: str | None, user_id: str, except_id: str | None = None) -> None:
    """One person holds a code once per day; checked here so the screen gets a reason instead of a constraint error."""
    taken = repository.same_slot(db, day, code_id, user_id)
    if taken is not None and taken.id != except_id:
        raise DomainError(messages.DUPLICATE, status=CONFLICT)


def _ensure_no_overlap(db: Session, day: date, code_id: str | None, user_id: str, except_ids: Collection[str] = ()) -> None:
    """One person may hold several shifts a day, as long as their hours do not cross."""
    window = work_window(day, None, repository.find_code(db, code_id) if code_id else None)
    for other in repository.around(db, day, user_id, except_ids):
        if overlaps(window, work_window(other.date, other, other.shift_code)):
            other_code = other.shift_code.code if other.shift_code else "-"
            raise DomainError(messages.OVERLAP.format(other=other_code, username=other.user.username), status=CONFLICT)


def _ensure_not_attended(db: Session, schedule: Schedule) -> None:
    """A clock-in belongs to its person and day, so an attended assignment is never moved or handed over."""
    if repository.has_clock_in(db, schedule.id):
        raise DomainError(messages.ALREADY_ATTENDED.format(username=schedule.user.username), status=CONFLICT)


def _ensure_role(db: Session, role_id: str | None) -> None:
    """The role is only the day's label on the board, so it is checked to exist and nothing more."""
    if role_id is not None and not repository.role_exists(db, role_id):
        raise DomainError(messages.ROLE_NOT_FOUND, status=NOT_FOUND)


def _apply_window(db: Session, schedule: Schedule) -> None:
    code = repository.find_code(db, schedule.shift_code_id) if schedule.shift_code_id else None
    schedule.starts_at, schedule.ends_at = stored_window(schedule.date, code)


def _note(text: str | None) -> str | None:
    return (text or "").strip() or None
