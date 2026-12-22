"""Turns planned days into the range screen's response schemas."""
from app.models.shift_code import ShiftCode
from web.management.schedule.ranges import messages
from web.management.schedule.ranges.domain import PlannedDay, RangeResult
from web.management.schedule.ranges.schemas import OccupiedDayOut, RangeResultOut


def _code_text(code: ShiftCode | None) -> str:
    return code.code if code else messages.NO_CODE


def occupied_day_out(day: PlannedDay) -> OccupiedDayOut:
    current = [_code_text(schedule.shift_code) for schedule in day.removed_assignments] + [messages.DAY_OFF for _ in day.removed_days_off]
    return OccupiedDayOut(date=day.date, current=current, kept_reason=day.kept_reason)


def range_result_out(result: RangeResult) -> RangeResultOut:
    return RangeResultOut(saved=result.saved, unchanged=result.unchanged, kept=[occupied_day_out(day) for day in result.kept])
