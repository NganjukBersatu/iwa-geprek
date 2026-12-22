"""Aturan jam kode shift: jam mulai dan selesai harus berbeda, dan jam selesai yang lebih awal berarti hari berikutnya."""
from app.core.errors import DomainError
from app.employee.schedule.constants import MINUTES_PER_DAY
from app.employee.schedule.window import clock_minutes
from web.management.shift_codes import messages
from web.management.shift_codes.constants import (
    CODE_SHIFT_SAME_CLOCK,
    CODE_START_AT_24,
    PROBLEM_SAME,
)


def problem(start_clock: str | None, end_clock: str | None) -> str | None:
    """Kode yang sudah tersimpan: jam yang tidak wajar tanpa memandang tanda; kode lama yang melewati tengah malam tidak dianggap masalah."""
    if not start_clock or not end_clock:
        return None
    return PROBLEM_SAME if clock_minutes(start_clock) == clock_minutes(end_clock) else None


def ensure_valid(start_clock: str, end_clock: str) -> None:
    start, end = clock_minutes(start_clock), clock_minutes(end_clock)
    if start >= MINUTES_PER_DAY:
        raise DomainError(messages.START_AT_24, code=CODE_START_AT_24, field="start_clock")
    if end == start:
        raise DomainError(messages.END_SAME_AS_START.format(end=end_clock), code=CODE_SHIFT_SAME_CLOCK, field="end_clock")
