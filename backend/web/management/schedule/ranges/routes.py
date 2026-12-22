"""HTTP surface of scheduling one person over a date range; every rule lives in the service."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import require_permission
from app.core.database import get_db
from app.employee.schedule.constants import PERMISSION_MANAGE
from app.models.user import User
from web.management.schedule.ranges import service
from web.management.schedule.ranges.domain import DayDraft, RangeDraft
from web.management.schedule.ranges.mappers import occupied_day_out, range_result_out
from web.management.schedule.ranges.schemas import OccupiedDayOut, RangeIn, RangeResultOut, RangeSaveIn

router = APIRouter(prefix="/schedule/ranges", tags=["v2-schedule"])


def _draft(body: RangeIn) -> RangeDraft:
    return RangeDraft(body.user_id, body.role_id, tuple(DayDraft(day.date, day.shift_code_id) for day in body.days), body.mode)


@router.post("/check", response_model=list[OccupiedDayOut])
def check_range(
    body: RangeIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    """Changes nothing: the days where a shift or day off has to go first, shown before anything is replaced."""
    return [occupied_day_out(day) for day in service.occupied_days(db, user.locked_outlet_id, _draft(body))]


@router.post("", response_model=RangeResultOut)
def save_range(
    body: RangeSaveIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    return range_result_out(service.save(db, user.locked_outlet_id, _draft(body), frozenset(body.replace_dates)))
