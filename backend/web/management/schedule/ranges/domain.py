"""What the range service receives and answers."""
import enum
from dataclasses import dataclass
from datetime import date

from app.models.day_off import DayOff
from app.models.schedule import Schedule
from app.models.shift_code import ShiftCode


@dataclass(frozen=True)
class DayDraft:
    date: date
    shift_code_id: str


@dataclass(frozen=True)
class RangeDraft:
    user_id: str
    role_id: str | None
    days: tuple[DayDraft, ...]


class DayState(enum.Enum):
    FREE = "free"
    SAME = "same"
    REPLACEABLE = "replaceable"
    KEPT = "kept"


@dataclass(frozen=True)
class PlannedDay:
    """One requested day next to what the person already has on it."""

    date: date
    code: ShiftCode
    assignments: tuple[Schedule, ...]
    days_off: tuple[DayOff, ...]
    state: DayState
    kept_reason: str | None = None


@dataclass(frozen=True)
class RangeResult:
    saved: int
    unchanged: int
    kept: tuple[PlannedDay, ...]
