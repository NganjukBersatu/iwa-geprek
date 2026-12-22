import datetime as dt

from pydantic import BaseModel, Field

from web.management.schedule.ranges.domain import RangeMode


class RangeDayIn(BaseModel):
    date: dt.date
    shift_code_id: str | None = Field(min_length=1, description="A work code, a code marked as a day off, or null to empty the day; repeat the date for several shifts")


class RangeIn(BaseModel):
    user_id: str = Field(min_length=1)
    role_id: str | None = Field(None, description="The role label of the working days; it grants no permission")
    days: list[RangeDayIn] = Field(min_length=1, description="Every day to schedule; a date left out is not touched")
    mode: RangeMode = Field(RangeMode.SET, description="add keeps the shifts already there; set makes each day hold exactly what is sent")


class RangeSaveIn(RangeIn):
    replace_dates: list[dt.date] = Field(default_factory=list, description="The occupied dates the admin confirmed to replace")


class OccupiedDayOut(BaseModel):
    date: dt.date
    current: list[str] = Field(description="The shifts or days off that have to go for the new schedule")
    kept_reason: str | None = Field(description="Set when the day is never replaced, and says why")


class RangeResultOut(BaseModel):
    saved: int
    unchanged: int
    kept: list[OccupiedDayOut]
