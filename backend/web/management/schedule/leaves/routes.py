"""HTTP surface of the approved leave on the schedule; deciding on leave stays with the leave requests."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.auth import readable_outlet_id, require_permission
from app.core.database import get_db
from app.core.date_range import Bound
from app.core.errors import DomainError
from app.employee.schedule import rules
from app.employee.schedule.constants import PERMISSION_VIEW
from app.models.user import User
from web.management.leave_requests.constants import PERMISSION_MANAGE
from web.management.schedule.leaves import repository
from web.management.schedule.leaves.schemas import LeaveOut

router = APIRouter(prefix="/schedule/leaves", tags=["v2-schedule"])


@router.get("", response_model=list[LeaveOut])
def list_leaves(
    start: Bound | None = Query(None, description="Defaults to Monday of this week"),
    end: Bound | None = Query(None, description="Defaults to six days after the start"),
    outlet_id: str | None = Depends(readable_outlet_id),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_VIEW)),
):
    try:
        first, last = rules.week_range(start, end)
    except DomainError as error:
        raise HTTPException(status_code=error.status, detail=error.message) from error
    # Alasan izin bisa memuat keterangan kesehatan, jadi hanya untuk yang boleh mengelola pengajuan.
    may_read_reason = user.allows(PERMISSION_MANAGE)
    return [
        LeaveOut(id=leave.id, user_id=leave.user_id, user_username=username, type=leave.type, start_date=leave.start_date, end_date=leave.end_date, reason=leave.reason if may_read_reason else None)
        for leave, username in repository.approved_in(db, first, last, outlet_id)
    ]
