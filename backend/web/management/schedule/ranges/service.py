"""Scheduling one person over a date range: every day is saved in one transaction, or none is."""
import uuid
from collections import defaultdict
from collections.abc import Collection, Iterable
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.clock import now
from app.core.errors import DomainError
from app.employee.schedule import rules
from app.employee.schedule.assignment import overlaps, stored_window, work_window
from app.models.day_off import DayOff
from app.models.schedule import Schedule
from app.models.shift_code import ShiftCode
from app.models.user import User
from web.management.schedule.ranges import messages, repository
from web.management.schedule.ranges.domain import DayState, PlannedDay, RangeDraft, RangeMode, RangeResult
from web.management.schedule.ranges.repository import Attended

FORBIDDEN = 403
NOT_FOUND = 404
CONFLICT = 409
ONE_DAY = timedelta(days=1)


def occupied_days(db: Session, locked_outlet_id: str | None, draft: RangeDraft) -> list[PlannedDay]:
    """The days where something has to go first, so the admin decides before anything is replaced."""
    _, plan = _plan(db, locked_outlet_id, draft, lock=False)
    return [day for day in plan if day.state in (DayState.REPLACEABLE, DayState.KEPT)]


def save(db: Session, locked_outlet_id: str | None, draft: RangeDraft, confirmed: Collection[date]) -> RangeResult:
    """Only the days the admin confirmed are replaced; a day filled after the confirmation refuses the whole save."""
    repository.lock_person(db, draft.user_id)
    user, plan = _plan(db, locked_outlet_id, draft, lock=True)
    if any(day.state is DayState.REPLACEABLE and day.date not in confirmed for day in plan):
        raise DomainError(messages.UNCONFIRMED, status=CONFLICT)
    written = [day for day in plan if day.is_written]
    for day in written:
        for replaced in (*day.removed_assignments, *day.removed_days_off):
            db.delete(replaced)
    # Yang lama dihapus lebih dulu, karena SQLAlchemy menulis baris baru sebelum penghapusan.
    db.flush()
    current = now()
    for day in written:
        for schedule in day.relabeled:
            schedule.role_id = draft.role_id
            schedule.is_regular = False
            schedule.updated_at = current
        db.add_all(_entry(user, day.date, code, draft.role_id) for code in day.added)
    db.commit()
    return RangeResult(
        saved=len(written),
        unchanged=sum(1 for day in plan if day.state is DayState.SAME),
        kept=tuple(day for day in plan if day.state is DayState.KEPT),
    )


def _plan(db: Session, locked_outlet_id: str | None, draft: RangeDraft, *, lock: bool) -> tuple[User, list[PlannedDay]]:
    requested = _requested(draft)
    dates = set(requested)
    user = rules.active_user(db, draft.user_id)
    if locked_outlet_id and user.outlet_id != locked_outlet_id:
        raise DomainError(messages.OTHER_BRANCH, status=FORBIDDEN, field="user_id")
    if not user.outlet_id:
        raise DomainError(messages.NO_BRANCH.format(username=user.username), field="user_id")
    if draft.role_id is not None and not repository.role_exists(db, draft.role_id):
        raise DomainError(messages.ROLE_NOT_FOUND, status=NOT_FOUND, field="role_id")
    codes = repository.codes_by_id(db, {code_id for ids in requested.values() for code_id in ids})

    # Hari sebelum dan sesudahnya ikut dibaca, karena shift malam bisa menyentuh hari berikutnya.
    around = dates | {day - ONE_DAY for day in dates} | {day + ONE_DAY for day in dates}
    assignments: dict[date, list[Schedule]] = defaultdict(list)
    for schedule in repository.assignments_on(db, user.id, around, lock=lock):
        assignments[schedule.date].append(schedule)
    days_off: dict[date, list[DayOff]] = defaultdict(list)
    for day_off in repository.days_off_on(db, user.id, dates):
        days_off[day_off.date].append(day_off)
    # Dibaca setelah jadwal dikunci, supaya absen yang baru saja masuk ikut terlihat.
    attended = repository.attended(db, user.id, dates)

    plan = []
    for day in sorted(requested):
        held = assignments[day]
        held_ids = {schedule.shift_code_id for schedule in held}
        wanted = [_usable_code(codes.get(code_id), user, held_ids) for code_id in requested[day]]
        plan.append(_planned(day, wanted, held, days_off[day], draft, attended, locked_outlet_id))
    _ensure_no_overlap(plan, assignments)
    return user, plan


def _requested(draft: RangeDraft) -> dict[date, list[str]]:
    """The codes asked for on each date; an empty list empties the day."""
    if not draft.days:
        raise DomainError(messages.NO_DAYS)
    requested: dict[date, list[str]] = {}
    emptied: set[date] = set()
    for day in draft.days:
        ids = requested.setdefault(day.date, [])
        if day.shift_code_id is None:
            emptied.add(day.date)
        elif day.shift_code_id in ids:
            raise DomainError(messages.SHIFT_REPEATED, field="shift_code_id")
        else:
            ids.append(day.shift_code_id)
    if emptied and draft.mode is RangeMode.ADD:
        raise DomainError(messages.CODE_REQUIRED, field="shift_code_id")
    if any(requested[day] for day in emptied):
        raise DomainError(messages.EMPTY_WITH_SHIFT, field="shift_code_id")
    return requested


def _usable_code(code: ShiftCode | None, user: User, held_ids: Collection[str | None]) -> ShiftCode:
    """A code of the person's own branch, or one the day already holds because they are lent to another branch."""
    if code is None or (code.outlet_id != user.outlet_id and code.id not in held_ids):
        raise DomainError(messages.CODE_NOT_IN_BRANCH, status=NOT_FOUND, field="shift_code_id")
    return code


def _planned(
    day: date,
    wanted: list[ShiftCode],
    held: list[Schedule],
    days_off: list[DayOff],
    draft: RangeDraft,
    attended: Attended,
    locked_outlet_id: str | None,
) -> PlannedDay:
    has_day_off = any(code.is_day_off for code in wanted)
    if has_day_off and len(wanted) > 1:
        raise DomainError(messages.DAY_OFF_WITH_SHIFT, field="shift_code_id")
    wanted_ids = {code.id for code in wanted}
    present_ids = {item.shift_code_id for item in (*held, *days_off)}
    added = tuple(code for code in wanted if code.id not in present_ids)

    if draft.mode is RangeMode.SET or (has_day_off and added):
        removed = tuple(item for item in held if item.shift_code_id not in wanted_ids)
        removed_off = tuple(item for item in days_off if item.shift_code_id not in wanted_ids)
    elif added:
        removed = tuple(item for item in held if _crosses(item, day, added))
        removed_off = tuple(days_off)
    else:
        removed, removed_off = (), ()

    relabeled = tuple(
        item
        for item in held
        if draft.role_id is not None
        and item.shift_code_id in wanted_ids
        and item.role_id != draft.role_id
        and not attended.covers(item)
    )
    state, reason = DayState.FREE, None
    if removed or removed_off:
        state, reason = _replacing(day, removed, removed_off, attended, locked_outlet_id)
    elif not added and not relabeled:
        state = DayState.SAME
    return PlannedDay(day, added, removed, removed_off, relabeled, state, reason)


def _replacing(
    day: date, removed: tuple[Schedule, ...], removed_off: tuple[DayOff, ...], attended: Attended, locked_outlet_id: str | None
) -> tuple[DayState, str | None]:
    if any(attended.covers(item) for item in removed) or (removed_off and day in attended.dates):
        return DayState.KEPT, messages.HAS_ATTENDANCE
    if locked_outlet_id and any(item.outlet_id != locked_outlet_id for item in (*removed, *removed_off)):
        return DayState.KEPT, messages.HELD_BY_OTHER_BRANCH
    return DayState.REPLACEABLE, None


def _crosses(schedule: Schedule, day: date, codes: Iterable[ShiftCode]) -> bool:
    window = work_window(schedule.date, schedule, schedule.shift_code)
    return any(overlaps(window, work_window(day, None, code)) for code in codes)


def _ensure_no_overlap(plan: list[PlannedDay], assignments: dict[date, list[Schedule]]) -> None:
    """The new shifts against each other and against every shift that stays, the days next to them included."""
    written = [day for day in plan if day.is_written]
    gone = {item.id for day in written for item in day.removed_assignments}
    # Dikelompokkan per tanggal, karena shift paling jauh hanya menyentuh hari di sebelahnya.
    staying: dict[date, list] = defaultdict(list)
    for day_held, items in assignments.items():
        staying[day_held] = [(work_window(item.date, item, item.shift_code), item.shift_code) for item in items if item.id not in gone]
    for day in written:
        for code in day.added:
            window = work_window(day.date, None, code) if not code.is_day_off else None
            nearby = (*staying[day.date - ONE_DAY], *staying[day.date], *staying[day.date + ONE_DAY])
            for other_window, other in nearby:
                if overlaps(window, other_window):
                    raise DomainError(
                        messages.OVERLAP.format(code=code.code, other=other.code if other else messages.NO_CODE, date=f"{day.date:%d/%m/%Y}"),
                        status=CONFLICT,
                        field="shift_code_id",
                    )
            staying[day.date].append((window, code))


def _entry(user: User, day: date, code: ShiftCode, role_id: str | None) -> Schedule | DayOff:
    if code.is_day_off:
        return DayOff(id=str(uuid.uuid4()), outlet_id=user.outlet_id, date=day, user_id=user.id, shift_code_id=code.id)
    current = now()
    starts_at, ends_at = stored_window(day, code)
    return Schedule(
        id=str(uuid.uuid4()),
        outlet_id=user.outlet_id,
        date=day,
        user_id=user.id,
        shift_code_id=code.id,
        role_id=role_id,
        starts_at=starts_at,
        ends_at=ends_at,
        created_at=current,
        updated_at=current,
    )
