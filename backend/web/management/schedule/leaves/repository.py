"""Database reads for the approved leave shown on the schedule."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.leave_request import LeaveRequest, LeaveStatus
from app.models.user import User


def approved_in(db: Session, start: date, end: date, outlet_id: str | None) -> list[tuple[LeaveRequest, str]]:
    """Each leave with the username of its owner."""
    filters = [LeaveRequest.status == LeaveStatus.APPROVED, LeaveRequest.start_date <= end, LeaveRequest.end_date >= start]
    if outlet_id:
        filters.append(LeaveRequest.outlet_id == outlet_id)
    statement = select(LeaveRequest, User.username).join(User, User.id == LeaveRequest.user_id).where(*filters)
    return [(leave, username) for leave, username in db.execute(statement.order_by(LeaveRequest.start_date, LeaveRequest.id)).all()]
