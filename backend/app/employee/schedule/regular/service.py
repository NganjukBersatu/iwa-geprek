"""Fills schedules from each person's regular shift; days set by hand and days with attendance are never touched."""
import uuid
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app.core import protection
from app.core.clock import local_date
from app.core.errors import DomainError
from app.employee.schedule.assignment import Window, overlaps, stored_window, work_window
from app.employee.schedule.constants import DAYS_IN_WEEK, MAX_PLANNED_DAYS, REGULAR_FILL_BATCH, REGULAR_FILL_DAYS
from app.employee.schedule.regular import messages, repository
from app.models.day_off import DayOff
from app.models.regular_shift import RegularShift, RegularShiftCode
from app.models.role import Role
from app.models.schedule import Schedule
from app.models.shift_code import ShiftCode
from app.models.user import User

NOT_FOUND = 404
ONE_DAY = timedelta(days=1)

EVERY_WEEKDAY = frozenset(range(DAYS_IN_WEEK))

Slot = tuple[str, date]
Pattern = tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Plan:
    """The shift code ids of each day, per person; an empty day is off, the first is Monday of this week, and the days repeat."""

    days: Mapping[str, Pattern]


@dataclass(frozen=True)
class Dates:
    first: date
    last: date
    weekdays: frozenset[int] = EVERY_WEEKDAY


@dataclass(frozen=True)
class Applied:
    people: int
    # Hari per orang yang sudah berisi jadwal buatan sendiri, jadi aturannya tidak berlaku di sana.
    kept_days: int


def own_days(db: Session, locked_outlet_id: str | None, plan: Plan, at: datetime) -> dict[str, list[date]]:
    """The days ahead set by hand that differ from the plan, per person; nothing is saved."""
    return _own_days(db, _checked(db, locked_outlet_id, plan, needs_work=False), plan, at)


def apply(db: Session, locked_outlet_id: str | None, plan: Plan, replace_own: bool, at: datetime, weekdays: frozenset[int] = EVERY_WEEKDAY) -> Applied:
    """Gives everyone in the plan their days from now on, replacing the rule they had; days set by hand on other weekdays stay."""
    people = _checked(db, locked_outlet_id, plan)
    kept = 0 if replace_own else sum(day.weekday() in weekdays for days in _own_days(db, people, plan, at).values() for day in days)
    _clear_ahead(db, [user.id for user in people], at, own_weekdays=weekdays if replace_own else frozenset())
    rules = repository.rules_of(db, [user.id for user in people])
    yesterday = local_date(at) - ONE_DAY
    for user in people:
        rule = rules.get(user.id)
        if rule is None:
            rule = rules[user.id] = RegularShift(user_id=user.id)
            db.add(rule)
        days = plan.days[user.id]
        rule.cycle_start = monday(at)
        rule.cycle_days = len(days)
        rule.days_off = [index for index, codes in enumerate(days) if not codes]
        rule.shifts = [RegularShiftCode(user_id=user.id, day_index=index, shift_code_id=code_id) for index, codes in enumerate(days) for code_id in codes]
        rule.filled_through = yesterday
        rule.updated_at = at
    # Kode shift tiap baris dibaca sekaligus sebelum jadwalnya diisi.
    db.flush()
    _fill(db, people, repository.rules_of(db, [user.id for user in people]), at)
    db.commit()
    return Applied(people=len(people), kept_days=kept)


def apply_on_dates(db: Session, locked_outlet_id: str | None, plan: Plan, dates: Dates, replace_own: bool, at: datetime) -> Applied:
    """Gives everyone in the plan their days on these dates and weekdays only, as days set by hand, so no regular shift overwrites them; past dates are the user's to correct."""
    if dates.last < dates.first:
        raise DomainError(messages.DATES_REVERSED, field="end")
    if (dates.last - dates.first).days >= MAX_PLANNED_DAYS:
        raise DomainError(messages.DATES_TOO_LONG.format(days=MAX_PLANNED_DAYS), field="end")
    first, last = dates.first, dates.last
    people = _checked(db, locked_outlet_id, plan, needs_work=False)
    ids = [user.id for user in people]
    replaced = [
        row
        for (_, day), rows in _open_days(db, ids, at, chosen_from=first).items()
        if first <= day <= last and day.weekday() in dates.weekdays and (replace_own or all(item.is_regular for item in rows))
        for row in rows
    ]
    repository.remove(db, [row.id for row in replaced if isinstance(row, Schedule)], [row.id for row in replaced if isinstance(row, DayOff)])
    held = _held(db, ids, first, last)
    attended = repository.attended_days(db, ids, first)
    codes = _work_codes(db, plan)
    start = monday(at)
    kept = 0
    for user in people:
        days = plan.days[user.id]
        role_id = _role_id(db, user)
        for day in (first + ONE_DAY * offset for offset in range((last - first).days + 1)):
            if day.weekday() not in dates.weekdays:
                continue
            slot = (user.id, day)
            wanted = [codes[code_id] for code_id in days[(day - start).days % len(days)]]
            free = not held.get(slot) and slot not in attended
            if not (free and _write_day(db, user, wanted, role_id, day, held, at, is_regular=False)):
                kept += 1
    db.commit()
    return Applied(people=len(people), kept_days=kept)


def _checked(db: Session, locked_outlet_id: str | None, plan: Plan, *, needs_work: bool = True) -> list[User]:
    people = _people(db, locked_outlet_id, plan.days)
    codes = _work_codes(db, plan)
    for user in people:
        if needs_work and not any(plan.days[user.id]):
            raise DomainError(messages.NO_WORKING_DAY.format(name=_name(user)), field="days")
        if not user.is_active:
            raise DomainError(messages.PERSON_INACTIVE.format(name=_name(user)), field="user_ids")
        protection.ensure_schedulable(user)
        if any(codes[code_id].outlet_id != user.outlet_id for day in plan.days[user.id] for code_id in day):
            raise DomainError(messages.OTHER_BRANCH.format(name=_name(user)), field="user_ids")
    return people


def monday(at: datetime) -> date:
    today = local_date(at)
    return today - ONE_DAY * today.weekday()


def _own_days(db: Session, people: list[User], plan: Plan, at: datetime) -> dict[str, list[date]]:
    first = monday(at)
    found: dict[str, list[date]] = defaultdict(list)
    for (user_id, day), rows in sorted(_open_days(db, [user.id for user in people], at).items()):
        if all(row.is_regular for row in rows):
            continue
        shifts = {row.shift_code_id for row in rows if isinstance(row, Schedule)}
        off = any(isinstance(row, DayOff) for row in rows)
        days = plan.days[user_id]
        wanted = set(days[(day - first).days % len(days)])
        same = shifts == wanted and off == (not wanted)
        if not same:
            found[user_id].append(day)
    return found


def stop(db: Session, locked_outlet_id: str | None, user_ids: Collection[str], at: datetime) -> int:
    people = _people(db, locked_outlet_id, user_ids)
    _forget(db, [user.id for user in people], at)
    db.commit()
    return len(people)


def follow_user(db: Session, user: User, at: datetime) -> None:
    """Keeps the rule true to the account: gone when the person leaves or changes branch, relabeled when their role changes. The caller commits."""
    rule = db.get(RegularShift, user.id)
    if rule is None:
        return
    leaving = not user.is_active or user.deleted_at is not None or user.role_id is None
    if leaving or any(shift.shift_code.outlet_id != user.outlet_id for shift in rule.shifts):
        _forget(db, [user.id], at)
        return
    repository.set_role_ahead(db, user.id, local_date(at), _role_id(db, user))


def top_up(db: Session, at: datetime) -> int:
    """Extends every schedule that ends too soon, a batch per transaction, and tells how many people were extended."""
    extended = 0
    while people := repository.lock_people_to_fill(db, _filled_through(at), REGULAR_FILL_BATCH):
        _fill(db, people, repository.rules_of(db, [user.id for user in people]), at)
        db.commit()
        extended += len(people)
    return extended


def _name(user: User) -> str:
    return user.name or user.username


def _role_id(db: Session, user: User) -> str | None:
    """The day's role label, which the tablet stations read; an admin role is no work label."""
    role = db.get(Role, user.role_id) if user.role_id else None
    return role.id if role is not None and not role.is_admin else None


def _filled_through(at: datetime) -> date:
    return local_date(at) + timedelta(days=REGULAR_FILL_DAYS)


def _people(db: Session, locked_outlet_id: str | None, user_ids: Collection[str]) -> list[User]:
    wanted = set(user_ids)
    if not wanted:
        raise DomainError(messages.NO_PEOPLE, field="user_ids")
    people = repository.lock_people(db, wanted)
    # Karyawan cabang lain dijawab tidak ditemukan, supaya keberadaannya tidak terungkap.
    if len(people) != len(wanted) or (locked_outlet_id and any(user.outlet_id != locked_outlet_id for user in people)):
        raise DomainError(messages.PERSON_NOT_FOUND, status=NOT_FOUND, field="user_ids")
    return people


def _work_codes(db: Session, plan: Plan) -> dict[str, ShiftCode]:
    patterns = set(plan.days.values())
    code_ids = {code_id for days in patterns for day in days for code_id in day}
    codes = {code.id: code for code in repository.codes(db, code_ids)}
    if len(codes) != len(code_ids):
        raise DomainError(messages.CODE_NOT_FOUND, status=NOT_FOUND, field="days")
    for code in codes.values():
        if code.is_day_off:
            raise DomainError(messages.CODE_IS_DAY_OFF.format(code=code.code), field="days")
    for days in patterns:
        crossing = _crossing([[codes[code_id] for code_id in day] for day in days])
        if crossing is not None:
            first, second = crossing
            raise DomainError(messages.CODES_OVERLAP.format(first=first.code, second=second.code), field="days")
    return codes


def _crossing(days: list[list[ShiftCode]]) -> tuple[ShiftCode, ShiftCode] | None:
    """Two shifts of the pattern that cannot both be worked, a night shift running into the next morning included."""
    today = date.min + ONE_DAY * DAYS_IN_WEEK
    for index, codes in enumerate(days):
        following = days[(index + 1) % len(days)]
        for position, first in enumerate(codes):
            window = work_window(today, None, first)
            for second in codes[position + 1 :]:
                if overlaps(window, work_window(today, None, second)):
                    return first, second
            for second in following:
                if overlaps(window, work_window(today + ONE_DAY, None, second)):
                    return first, second
    return None


def _forget(db: Session, user_ids: list[str], at: datetime) -> None:
    _clear_ahead(db, user_ids, at)
    for rule in repository.rules_of(db, user_ids).values():
        db.delete(rule)
    db.flush()


def _started(windows: Iterable[Window | None], at: datetime) -> bool:
    return any(window is not None and window[0] <= at for window in windows)


def _open_days(db: Session, user_ids: list[str], at: datetime, chosen_from: date | None = None) -> dict[Slot, list[Schedule | DayOff]]:
    """What is scheduled from today on, without the days attended or already under way; dates chosen by hand only keep the attended ones."""
    today = local_date(at)
    first = chosen_from or today
    held: dict[Slot, list[Schedule | DayOff]] = defaultdict(list)
    # Tanpa batas akhir, karena jadwal buatan sendiri bisa lebih jauh daripada isian otomatis.
    last = date.max
    for row in (*repository.schedules_between(db, user_ids, first, last), *repository.days_off_between(db, user_ids, first, last)):
        held[row.user_id, row.date].append(row)
    attended = repository.attended_days(db, user_ids, first)
    found: dict[Slot, list[Schedule | DayOff]] = {}
    for slot, rows in held.items():
        shifts = [row for row in rows if isinstance(row, Schedule)]
        if slot in attended or any(row.clock_in_used for row in shifts):
            continue
        if chosen_from is None and slot[1] == today and _started((work_window(row.date, row, row.shift_code) for row in shifts), at):
            continue
        found[slot] = rows
    return found


def _clear_ahead(db: Session, user_ids: list[str], at: datetime, own_weekdays: frozenset[int] = frozenset()) -> None:
    """Removes what the rule filled on the open days, and on own_weekdays also what was set there by hand."""
    rows = [row for (_, day), held in _open_days(db, user_ids, at).items() if day.weekday() in own_weekdays or all(item.is_regular for item in held) for row in held]
    schedule_ids = [row.id for row in rows if isinstance(row, Schedule)]
    repository.remove(db, schedule_ids, [row.id for row in rows if isinstance(row, DayOff)])


def _held(db: Session, user_ids: list[str], first: date, last: date) -> dict[Slot, list[Window | None]]:
    held: dict[Slot, list[Window | None]] = defaultdict(list)
    # Hari sebelum dan sesudahnya ikut dibaca, karena shift malam bisa menyentuh hari berikutnya.
    for schedule in repository.schedules_between(db, user_ids, first - ONE_DAY, last + ONE_DAY):
        held[schedule.user_id, schedule.date].append(work_window(schedule.date, schedule, schedule.shift_code))
    for day_off in repository.days_off_between(db, user_ids, first, last):
        held[day_off.user_id, day_off.date].append(None)
    return held


def _fill(db: Session, people: list[User], rules: dict[str, RegularShift], at: datetime) -> None:
    """Writes the days after filled_through that hold nothing yet."""
    today, last = local_date(at), _filled_through(at)
    ids = [user.id for user in people]
    held = _held(db, ids, today, last)
    attended = repository.attended_days(db, ids, today)
    for user in people:
        rule = rules[user.id]
        codes = {
            index: usable
            for index, day_codes in rule.codes_by_index().items()
            if (usable := [code for code in day_codes if not code.is_day_off and code.outlet_id == user.outlet_id])
        }
        role_id = _role_id(db, user)
        day = max(rule.filled_through + ONE_DAY, today)
        rule.filled_through = max(rule.filled_through, last)
        while codes and day <= last:
            slot = (user.id, day)
            if not held.get(slot) and slot not in attended:
                index = rule.index_of(day)
                if index in rule.days_off or codes.get(index):
                    _write_day(db, user, codes.get(index, []), role_id, day, held, at, is_regular=True)
            day += ONE_DAY
    db.flush()


def _write_day(
    db: Session, user: User, codes: list[ShiftCode], role_id: str | None, day: date, held: dict[Slot, list[Window | None]], at: datetime, *, is_regular: bool
) -> bool:
    """Writes the shifts of an empty day, or a day off without any; False when the day cannot take them."""
    if not codes:
        db.add(DayOff(id=str(uuid.uuid4()), outlet_id=user.outlet_id, date=day, user_id=user.id, is_regular=is_regular))
        return True
    windows = [work_window(day, None, code) for code in codes]
    # Isian otomatis melewati shift hari ini yang sudah mulai, supaya tidak ada yang langsung tercatat terlambat atau alfa.
    if is_regular and day == local_date(at) and _started(windows, at):
        return False
    nearby = (*held.get((user.id, day - ONE_DAY), ()), *held.get((user.id, day + ONE_DAY), ()))
    if any(overlaps(window, other) for window in windows for other in nearby):
        return False
    for code in codes:
        starts_at, ends_at = stored_window(day, code)
        db.add(
            Schedule(
                id=str(uuid.uuid4()),
                outlet_id=user.outlet_id,
                date=day,
                user_id=user.id,
                shift_code_id=code.id,
                role_id=role_id,
                starts_at=starts_at,
                ends_at=ends_at,
                is_regular=is_regular,
                created_at=at,
                updated_at=at,
            )
        )
    held[user.id, day].extend(windows)
    return True
