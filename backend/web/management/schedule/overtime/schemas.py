import datetime as dt

from pydantic import BaseModel, Field

from app.employee.overtime.constants import NOTE_MAX_LENGTH


class DayOvertimeCreateIn(BaseModel):
    user_id: str
    started_at: dt.datetime
    ended_at: dt.datetime
    note: str | None = Field(None, max_length=NOTE_MAX_LENGTH)


class DayOvertimeOut(BaseModel):
    id: str
    user_id: str
    date: dt.date
    started_at: dt.datetime
    ended_at: dt.datetime | None
    note: str | None
