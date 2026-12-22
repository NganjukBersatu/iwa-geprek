from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, ForeignKey, SmallInteger, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.shift_code import ShiftCode


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class RegularShiftCode(Base):
    """One of the shifts a person works on one day of the cycle."""

    __tablename__ = "regular_shift_codes"

    user_id: Mapped[str] = mapped_column(String, ForeignKey("regular_shifts.user_id", ondelete="CASCADE"), primary_key=True)
    # Counted from cycle_start of the rule: 0 is its first day.
    day_index: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    shift_code_id: Mapped[str] = mapped_column(String, ForeignKey("shift_codes.id", ondelete="CASCADE"), primary_key=True)

    shift_code: Mapped[ShiftCode] = relationship(ShiftCode, lazy="selectin")


class RegularShift(Base):
    """The days one person works, repeated until told otherwise; the schedule rows are filled from it ahead of time."""

    __tablename__ = "regular_shifts"

    user_id: Mapped[str] = mapped_column(String, primary_key=True)
    cycle_start: Mapped[date] = mapped_column(Date)
    cycle_days: Mapped[int] = mapped_column(SmallInteger)
    # Day indexes off; a day with neither a shift nor a day off lost its shift code and is left empty.
    days_off: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger))
    # Days up to here were filled once and are never filled again, so one emptied by hand stays empty.
    filled_through: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    shifts: Mapped[list[RegularShiftCode]] = relationship(RegularShiftCode, lazy="selectin", cascade="all, delete-orphan", passive_deletes=True)

    def index_of(self, day: date) -> int:
        return (day - self.cycle_start).days % self.cycle_days

    def codes_by_index(self) -> dict[int, list[ShiftCode]]:
        found: dict[int, list[ShiftCode]] = {}
        for shift in self.shifts:
            found.setdefault(shift.day_index, []).append(shift.shift_code)
        return found

    def pattern_from(self, day: date) -> list[list[str]]:
        """The shift code ids of each day of the cycle, told as if the cycle began on the given day."""
        codes = self.codes_by_index()
        first = self.index_of(day)
        return [[code.id for code in codes.get((first + step) % self.cycle_days, [])] for step in range(self.cycle_days)]
