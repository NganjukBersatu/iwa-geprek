"""Removing wrongly entered attendance over a date range: one person list, one summary, one transaction."""
import logging
from datetime import date

from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.employee.schedule.regular import repository as regular_repository
from app.models.user import User
from web.management.attendance import messages, repository
from web.management.attendance.constants import CONFLICT, MAX_REMOVAL_DAYS
from web.management.attendance.domain import RemovalCounts, RemovalPerson, RemovalRange

log = logging.getLogger("cafe.attendance")


def preview(db: Session, admin: User, span: RemovalRange) -> list[RemovalPerson]:
    """Changes nothing: everyone with something in the range, so wrong entries of inactive people are found too."""
    outlet_id = _checked(admin, span)
    records = repository.records_in(db, span.start, span.end, outlet_id)
    schedules = repository.schedules_in(db, span.start, span.end, outlet_id)
    days_off = repository.days_off_in(db, span.start, span.end, outlet_id)
    ids = {row.user_id for row in (*records, *schedules, *days_off)}
    repeating = repository.repeating_users(db, ids)
    found: dict[str, RemovalPerson] = {
        user.id: RemovalPerson(user_id=user.id, name=user.name or user.username, username=user.username, repeats=user.id in repeating)
        for user in repository.users(db, ids)
    }
    for row in records:
        person = found[row.user_id]
        person.records += 1
        person.clocked += row.clock_in_at is not None
        person.record_dates.add(row.date)
    for row in schedules:
        found[row.user_id].schedules += 1
        found[row.user_id].planned_dates.add(row.date)
    for row in days_off:
        found[row.user_id].days_off += 1
        found[row.user_id].planned_dates.add(row.date)
    return sorted(found.values(), key=lambda person: person.name.lower())


def remove(
    db: Session, admin: User, span: RemovalRange, user_ids: list[str], include_schedules: bool, stop_repeating: bool, expected: RemovalCounts
) -> RemovalCounts:
    """All or nothing, and only when the rows still match the summary that was confirmed, so a repeated request removes nothing."""
    outlet_id = _checked(admin, span)
    # Kunci yang sama dengan simpan jadwal dan isian mingguan, supaya keduanya menunggu.
    people = regular_repository.lock_people(db, user_ids)
    schedules = repository.schedules_in(db, span.start, span.end, outlet_id, user_ids, lock=True)
    records = repository.records_in(db, span.start, span.end, outlet_id, user_ids, lock=True)
    days_off = repository.days_off_in(db, span.start, span.end, outlet_id, user_ids)
    removed = RemovalCounts(
        records=len(records),
        schedules=len(schedules) if include_schedules else 0,
        days_off=len(days_off) if include_schedules else 0,
    )
    if removed != expected:
        raise DomainError(messages.REMOVAL_CHANGED, status=CONFLICT)
    if removed == RemovalCounts():
        raise DomainError(messages.NOTHING_TO_REMOVE)

    repository.delete_records(db, [row.id for row in records])
    if include_schedules:
        regular_repository.remove(db, [row.id for row in schedules], [row.id for row in days_off])
        if stop_repeating:
            # Tanpa ini isian mingguan terus menambah tanggal baru ke depan.
            own = [person.id for person in people if not admin.locked_outlet_id or person.outlet_id == admin.locked_outlet_id]
            for rule in regular_repository.rules_of(db, own).values():
                db.delete(rule)
    else:
        repository.reopen_schedules(db, [row.schedule_id for row in records if row.schedule_id])
    db.commit()
    log.info(
        "attendance removed in bulk: user=%s start=%s end=%s branch=%s records=%d schedules=%d days_off=%d weekly_stopped=%s employees=%s",
        admin.id, span.start, span.end, outlet_id or "all", removed.records, removed.schedules, removed.days_off, include_schedules and stop_repeating, ",".join(sorted(user_ids)),
    )
    return removed


def _checked(admin: User, span: RemovalRange) -> str | None:
    """The branch the removal is confined to; a branch-bound admin never reaches another branch's rows."""
    _check_span(span.start, span.end)
    return admin.locked_outlet_id or span.outlet_id


def _check_span(start: date, end: date) -> None:
    if end < start:
        raise DomainError(messages.RANGE_BACKWARDS)
    if (end - start).days >= MAX_REMOVAL_DAYS:
        raise DomainError(messages.REMOVAL_TOO_LONG.format(days=MAX_REMOVAL_DAYS))
