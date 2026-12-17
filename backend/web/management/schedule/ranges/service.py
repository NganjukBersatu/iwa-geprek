"""Scheduling one person over a date range: every day is saved in one transaction, or none is."""
import uuid
from collections import defaultdict
from collections.abc import Collection
from datetime import date

from sqlalchemy.orm import Session

from app.core.clock import now
from app.core.errors import DomainError
from app.employee.schedule import rules
from app.employee.schedule.assignment import stored_window
from app.models.day_off import DayOff
from app.models.schedule import Schedule
from app.models.shift_code import ShiftCode
from app.models.user import User
from web.management.schedule.ranges import messages, repository
from web.management.schedule.ranges.domain import DayState, PlannedDay, RangeDraft, RangeResult

FORBIDDEN = 403
NOT_FOUND = 404
CONFLICT = 409


def occupied_days(db: Session, locked_outlet_id: str | None, draft: RangeDraft) -> list[PlannedDay]:
    """The days that already hold something else, so the admin decides before anything is replaced."""
    _, plan = _plan(db, locked_outlet_id, draft, lock=False)
    return [day for day in plan if day.state in (DayState.REPLACEABLE, DayState.KEPT)]


def save(db: Session, locked_outlet_id: str | None, draft: RangeDraft, confirmed: Collection[date]) -> RangeResult:
    """Only the days the admin confirmed are replaced; a day filled after the confirmation refuses the whole save."""
    repository.lock_person(db, draft.user_id)
    user, plan = _plan(db, locked_outlet_id, draft, lock=True)
    if any(day.state is DayState.REPLACEABLE and day.date not in confirmed for day in plan):
        raise DomainError(messages.UNCONFIRMED, status=CONFLICT)
    written = [day for day in plan if day.state in (DayState.FREE, DayState.REPLACEABLE)]
    for day in written:
        for replaced in (*day.assignments, *day.days_off):
            db.delete(replaced)
        db.add(_entry(user, day, draft.role_id))
    db.commit()
    return RangeResult(
        saved=len(written),
        unchanged=sum(1 for day in plan if day.state is DayState.SAME),
        kept=tuple(day for day in plan if day.state is DayState.KEPT),
    )


def _plan(db: Session, locked_outlet_id: str | None, draft: RangeDraft, *, lock: bool) -> tuple[User, list[PlannedDay]]:
    dates = {day.date for day in draft.days}
    if not dates:
        raise DomainError(messages.NO_DAYS)
    if len(dates) != len(draft.days):
        raise DomainError(messages.DATE_REPEATED)
    user = rules.active_user(db, draft.user_id)
    if locked_outlet_id and user.outlet_id != locked_outlet_id:
        raise DomainError(messages.OTHER_BRANCH, status=FORBIDDEN, field="user_id")
    if not user.outlet_id:
        raise DomainError(messages.NO_BRANCH.format(username=user.username), field="user_id")
    if draft.role_id is not None and not repository.role_exists(db, draft.role_id):
        raise DomainError(messages.ROLE_NOT_FOUND, status=NOT_FOUND, field="role_id")
    codes = repository.codes_by_id(db, {day.shift_code_id for day in draft.days})

    assignments: dict[date, list[Schedule]] = defaultdict(list)
    for schedule in repository.assignments_on(db, user.id, dates, lock=lock):
        assignments[schedule.date].append(schedule)
    days_off: dict[date, list[DayOff]] = defaultdict(list)
    for day_off in repository.days_off_on(db, user.id, dates):
        days_off[day_off.date].append(day_off)
    # Dibaca setelah jadwal dikunci, supaya absen yang baru saja masuk ikut terlihat.
    attended = repository.attended_days(db, user.id, dates)

    plan = []
    for day in sorted(draft.days, key=lambda item: item.date):
        code = codes.get(day.shift_code_id)
        if code is None or code.outlet_id != user.outlet_id:
            raise DomainError(messages.CODE_NOT_IN_BRANCH, status=NOT_FOUND)
        held, off = tuple(assignments[day.date]), tuple(days_off[day.date])
        state, reason = _state(code, draft.role_id, held, off, day.date in attended, locked_outlet_id)
        plan.append(PlannedDay(day.date, code, held, off, state, reason))
    return user, plan


def _state(
    code: ShiftCode,
    role_id: str | None,
    assignments: tuple[Schedule, ...],
    days_off: tuple[DayOff, ...],
    attended: bool,
    locked_outlet_id: str | None,
) -> tuple[DayState, str | None]:
    if not assignments and not days_off:
        return DayState.FREE, None
    if _already_as_asked(code, role_id, assignments, days_off):
        return DayState.SAME, None
    if attended or any(schedule.clock_in_used for schedule in assignments):
        return DayState.KEPT, messages.HAS_ATTENDANCE
    if locked_outlet_id and any(item.outlet_id != locked_outlet_id for item in (*assignments, *days_off)):
        return DayState.KEPT, messages.HELD_BY_OTHER_BRANCH
    return DayState.REPLACEABLE, None


def _already_as_asked(code: ShiftCode, role_id: str | None, assignments: tuple[Schedule, ...], days_off: tuple[DayOff, ...]) -> bool:
    if len(assignments) + len(days_off) != 1:
        return False
    if code.is_day_off:
        return bool(days_off) and days_off[0].shift_code_id == code.id
    return bool(assignments) and assignments[0].shift_code_id == code.id and assignments[0].role_id == role_id


def _entry(user: User, day: PlannedDay, role_id: str | None) -> Schedule | DayOff:
    if day.code.is_day_off:
        return DayOff(id=str(uuid.uuid4()), outlet_id=user.outlet_id, date=day.date, user_id=user.id, shift_code_id=day.code.id)
    current = now()
    starts_at, ends_at = stored_window(day.date, day.code)
    return Schedule(
        id=str(uuid.uuid4()),
        outlet_id=user.outlet_id,
        date=day.date,
        user_id=user.id,
        shift_code_id=day.code.id,
        role_id=role_id,
        starts_at=starts_at,
        ends_at=ends_at,
        created_at=current,
        updated_at=current,
    )
