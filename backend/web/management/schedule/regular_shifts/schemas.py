import datetime as dt
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from app.employee.schedule.constants import DAYS_IN_WEEK

# Batas teknis satu permintaan: pola berulang paling panjang satu tahun.
MAX_CYCLE_DAYS = 52 * DAYS_IN_WEEK


def _whole_weeks(days: list[list[str]]) -> list[list[str]]:
    if len(days) % DAYS_IN_WEEK:
        raise ValueError("days must cover whole weeks")
    return days


CycleDays = Annotated[
    list[list[str]],
    Field(min_length=DAYS_IN_WEEK, max_length=MAX_CYCLE_DAYS, description="Shift code ids per day; the first day is Monday of this week, an empty day is off, and the days repeat"),
    AfterValidator(_whole_weeks),
]


Weekday = Annotated[int, Field(ge=0, lt=DAYS_IN_WEEK)]


class RegularShiftOut(BaseModel):
    user_id: str
    days: list[list[str]] = Field(description="Shift code ids per day; the first day is Monday of this week, an empty day is off, and the days repeat")
    filled_through: dt.date


class RegularShiftPersonIn(BaseModel):
    user_id: str
    days: CycleDays


class RegularShiftPlanIn(BaseModel):
    people: list[RegularShiftPersonIn] = Field(description="Everyone who gets a regular shift, each placed at the branch of their shifts")


class RegularShiftIn(RegularShiftPlanIn):
    replace_own: bool = Field(False, description="Also replaces the days ahead that were set by hand")
    weekdays: list[Weekday] | None = Field(None, min_length=1, max_length=DAYS_IN_WEEK, description="The weekdays being set, Monday is 0; days set by hand on the others stay. Empty means every weekday")


class RegularShiftDatesIn(RegularShiftIn):
    start: dt.date
    end: dt.date


class RegularShiftOwnDaysOut(BaseModel):
    user_id: str
    dates: list[dt.date] = Field(description="Days ahead set by hand that differ from the plan")


class RegularShiftStopIn(BaseModel):
    user_ids: list[str]


class RegularShiftResultOut(BaseModel):
    people: int
    kept_days: int = Field(description="Days already set by hand, counted per person, where the rule does not apply")


class RegularShiftStopOut(BaseModel):
    people: int
