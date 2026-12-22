"""The working and overtime windows of one scheduled assignment."""
from datetime import date, datetime, timedelta

from app.core.clock import as_aware
from app.employee.schedule.window import window_from_code
from app.models.schedule import Schedule
from app.models.shift_code import ShiftCode

Window = tuple[datetime, datetime]
ONE_DAY = timedelta(days=1)


def work_window(day: date, schedule: Schedule | None, code: ShiftCode | None) -> Window | None:
    """The one shift window everything uses: the schedule's stored instants, else the code's clocks on that day."""
    if schedule is not None and schedule.starts_at and schedule.ends_at:
        return as_aware(schedule.starts_at), as_aware(schedule.ends_at)
    if code is None:
        return None
    return window_from_code(day, code.start_clock, code.end_clock, code.duration_minutes)


def stored_window(day: date, code: ShiftCode | None) -> tuple[datetime | None, datetime | None]:
    """The instants a schedule stores for its code on that day; empty without a code or its clocks."""
    window = window_from_code(day, code.start_clock, code.end_clock, code.duration_minutes) if code is not None else None
    return window if window else (None, None)


def overlaps(first: Window | None, second: Window | None) -> bool:
    """Shifts that only touch, one ending when the other starts, do not overlap."""
    return first is not None and second is not None and first[0] < second[1] and second[0] < first[1]


def overtime_window(schedule: Schedule) -> Window | None:
    """Derived from the code's overtime clocks, on the schedule's date or the day after, whichever is closer to the shift."""
    code = schedule.shift_code
    if code is None:
        return None
    same_day = window_from_code(schedule.date, code.overtime_start_clock, code.overtime_end_clock)
    if same_day is None:
        return None
    # Lembur sesudah shift malam jatuh di hari berikutnya, bukan di pagi sebelum shiftnya mulai.
    next_day = (same_day[0] + ONE_DAY, same_day[1] + ONE_DAY)
    return min(same_day, next_day, key=lambda window: distance_from_shift(window, schedule))


def distance_from_shift(window: Window, schedule: Schedule) -> timedelta:
    """The time between a window and the shift; zero when they touch or overlap, or the shift has no hours."""
    shift = work_window(schedule.date, schedule, schedule.shift_code)
    return max(window[0] - shift[1], shift[0] - window[1], timedelta()) if shift else timedelta()
