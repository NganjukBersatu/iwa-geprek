"""HTTP surface of overtime set from the schedule; every rule lives in the service."""
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.auth import readable_outlet_id, require_permission
from app.core.clock import as_aware
from app.core.database import get_db
from app.core.date_range import Bound
from app.employee.schedule.constants import PERMISSION_MANAGE, PERMISSION_VIEW
from app.models.overtime import Overtime
from app.models.user import User
from web.management.schedule.overtime import service
from web.management.schedule.overtime.schemas import DayOvertimeCreateIn, DayOvertimeOut

router = APIRouter(prefix="/schedule/overtime", tags=["v2-schedule"])


def _out(item: Overtime) -> DayOvertimeOut:
    return DayOvertimeOut(id=item.id, user_id=item.user_id, date=item.date, started_at=as_aware(item.start_at), ended_at=as_aware(item.end_at) if item.end_at else None, note=item.note)


@router.get("", response_model=list[DayOvertimeOut])
def list_overtime(
    start: Bound | None = Query(None, description="Defaults to Monday of this week"),
    end: Bound | None = Query(None, description="Defaults to six days after the start"),
    outlet_id: str | None = Depends(readable_outlet_id),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(PERMISSION_VIEW)),
):
    return [_out(item) for item in service.in_range(db, start, end, outlet_id)]


@router.post("", response_model=DayOvertimeOut, status_code=status.HTTP_201_CREATED)
def create_day_overtime(body: DayOvertimeCreateIn, db: Session = Depends(get_db), user: User = Depends(require_permission(PERMISSION_MANAGE))):
    return _out(service.create(db, user.locked_outlet_id, body.user_id, body.started_at, body.ended_at, body.note))


@router.delete("/{overtime_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_day_overtime(overtime_id: str, db: Session = Depends(get_db), user: User = Depends(require_permission(PERMISSION_MANAGE))):
    service.delete(db, user.locked_outlet_id, overtime_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
