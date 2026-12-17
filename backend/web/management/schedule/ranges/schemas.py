import datetime as dt

from pydantic import BaseModel, Field

from app.employee.schedule.constants import MAX_RANGE_DAYS


class RangeDayIn(BaseModel):
    date: dt.date
    shift_code_id: str = Field(min_length=1, description="A work code, or a code marked as a day off")


class RangeIn(BaseModel):
    user_id: str = Field(min_length=1)
    role_id: str | None = Field(None, description="The role label of the working days; it grants no permission")
    days: list[RangeDayIn] = Field(min_length=1, max_length=MAX_RANGE_DAYS, description="Every day to schedule; a date left out is not touched")


class RangeSaveIn(RangeIn):
    replace_dates: list[dt.date] = Field(
        default_factory=list, max_length=MAX_RANGE_DAYS, description="The occupied dates the admin confirmed to replace"
    )


class OccupiedDayOut(BaseModel):
    date: dt.date
    current: list[str] = Field(description="The codes the day holds now")
    kept_reason: str | None = Field(description="Set when the day is never replaced, and says why")


class RangeResultOut(BaseModel):
    saved: int
    unchanged: int
    kept: list[OccupiedDayOut]
