import datetime as dt

from pydantic import BaseModel

from app.models.leave_request import LeaveType


class LeaveOut(BaseModel):
    """Only what the schedule shows; the reason and the attachment stay with the leave requests."""

    id: str
    user_id: str
    user_username: str
    type: LeaveType
    start_date: dt.date
    end_date: dt.date
