"""What the range service receives and answers."""
import enum
from dataclasses import dataclass
from datetime import date

from app.models.day_off import DayOff
from app.models.schedule import Schedule
from app.models.shift_code import ShiftCode


class RangeMode(str, enum.Enum):
    """ADD puts shifts next to what the day holds; SET makes the day hold exactly what is sent."""

    ADD = "add"
    SET = "set"


@dataclass(frozen=True)
class DayDraft:
    """One shift on one date; a date sent with several codes holds several shifts, and without a code it is emptied."""

    date: date
    shift_code_id: str | None


@dataclass(frozen=True)
class RangeDraft:
    user_id: str
    role_id: str | None
    days: tuple[DayDraft, ...]
    mode: RangeMode


class DayState(enum.Enum):
    FREE = "free"
    SAME = "same"
    REPLACEABLE = "replaceable"
    KEPT = "kept"


@dataclass(frozen=True)
class PlannedDay:
    """One requested day: what is added, what has to go for it, and which kept shifts get another role."""

    date: date
    added: tuple[ShiftCode, ...]
    removed_assignments: tuple[Schedule, ...]
    removed_days_off: tuple[DayOff, ...]
    relabeled: tuple[Schedule, ...]
    state: DayState
    kept_reason: str | None = None

    @property
    def is_written(self) -> bool:
        return self.state in (DayState.FREE, DayState.REPLACEABLE)


@dataclass(frozen=True)
class RangeResult:
    saved: int
    unchanged: int
    kept: tuple[PlannedDay, ...]
