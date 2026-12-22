"""HTTP surface of regular shifts: chosen once per group of people, without dates; every rule lives in the service."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import readable_outlet_id, require_permission
from app.core.clock import now
from app.core.database import get_db
from app.employee.schedule.constants import PERMISSION_MANAGE
from app.employee.schedule.regular import repository, service
from app.models.user import User
from web.management.schedule.regular_shifts.schemas import (
    RegularShiftDatesIn,
    RegularShiftIn,
    RegularShiftOut,
    RegularShiftOwnDaysOut,
    RegularShiftPlanIn,
    RegularShiftResultOut,
    RegularShiftStopIn,
    RegularShiftStopOut,
)

router = APIRouter(prefix="/schedule/regular-shifts", tags=["v2-schedule"])


def _plan(body: RegularShiftPlanIn) -> service.Plan:
    return service.Plan({person.user_id: tuple(tuple(dict.fromkeys(day)) for day in person.days) for person in body.people})


def _weekdays(body: RegularShiftIn) -> frozenset[int]:
    return service.EVERY_WEEKDAY if body.weekdays is None else frozenset(body.weekdays)


@router.get("", response_model=list[RegularShiftOut])
def list_regular_shifts(
    db: Session = Depends(get_db),
    outlet_id: str | None = Depends(readable_outlet_id),
    _user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    monday = service.monday(now())
    return [
        RegularShiftOut(user_id=rule.user_id, days=rule.pattern_from(monday), filled_through=rule.filled_through)
        for rule in repository.rules_in(db, outlet_id)
    ]


@router.post("/check", response_model=list[RegularShiftOwnDaysOut])
def check_regular_shift(
    body: RegularShiftPlanIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    """The days set by hand that this plan would not change by itself; nothing is saved."""
    found = service.own_days(db, user.locked_outlet_id, _plan(body), now())
    return [RegularShiftOwnDaysOut(user_id=user_id, dates=dates) for user_id, dates in found.items()]


@router.put("", response_model=RegularShiftResultOut)
def apply_regular_shift(
    body: RegularShiftIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    applied = service.apply(db, user.locked_outlet_id, _plan(body), body.replace_own, now(), _weekdays(body))
    return RegularShiftResultOut(people=applied.people, kept_days=applied.kept_days)


@router.post("/dates", response_model=RegularShiftResultOut)
def apply_on_dates(
    body: RegularShiftDatesIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    """The plan for these dates only; the regular shift itself does not change."""
    applied = service.apply_on_dates(db, user.locked_outlet_id, _plan(body), service.Dates(body.start, body.end, _weekdays(body)), body.replace_own, now())
    return RegularShiftResultOut(people=applied.people, kept_days=applied.kept_days)


@router.post("/stop", response_model=RegularShiftStopOut)
def stop_regular_shift(
    body: RegularShiftStopIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_MANAGE)),
):
    """The days the rule filled from now on are emptied; days set by hand and days gone by stay."""
    return RegularShiftStopOut(people=service.stop(db, user.locked_outlet_id, body.user_ids, now()))
