"""Managing a branch's sales sources, optionally saving the same settings at every other active branch."""
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import master_id
from app.core.branches import branch_ids_in_scope
from app.core.errors import CONFLICT, NOT_FOUND, DomainError
from app.core.orders.sales_channels import KIND_STORE, KIND_THIRD_PARTY, STORE_LABEL
from app.models.sales_channel import SalesChannel
from app.models.user import User
from web.management.sales_channels import messages, repository
from web.management.sales_channels.domain import ONLY_HERE, SaveResult, SkippedBranch

# Settings copied to the same source at other branches; the store source keeps all of them at their fixed values.
PRICE_SETTINGS = ("price_markup_kind", "price_markup_percent", "price_markup_amount", "price_rounding")
SETTINGS = (*PRICE_SETTINGS, "commission_percent", "commission_tax_percent", "fixed_fee", "includes_restaurant_tax", "needs_external_ref")
FIXED_FOR_STORE = ("label", *SETTINGS)


def list_channels(db: Session, outlet_id: str | None) -> list[SalesChannel]:
    """Inactive ones included, so they can be switched back on. No branch means every active branch."""
    return repository.of_branches(db, branch_ids_in_scope(db, outlet_id))


def get(db: Session, locked_outlet_id: str | None, channel_id: str) -> SalesChannel:
    """A source of another branch answers as missing for an account bound to one branch."""
    channel = repository.find(db, channel_id)
    if channel is None or (locked_outlet_id and channel.outlet_id != locked_outlet_id):
        raise DomainError(messages.NOT_FOUND, status=NOT_FOUND)
    return channel


def own(db: Session, outlet_id: str, channel_id: str) -> SalesChannel:
    channel = repository.find(db, channel_id)
    if channel is None or channel.outlet_id != outlet_id:
        raise DomainError(messages.NOT_FOUND, status=NOT_FOUND)
    return channel


def _checked_label(db: Session, outlet_id: str, label: str, keeping_id: str | None) -> str:
    if label.lower() == STORE_LABEL.lower():
        raise DomainError(messages.LABEL_RESERVED, status=CONFLICT, field="label")
    owner = repository.label_owner(db, outlet_id, label)
    if owner is not None and owner.id != keeping_id:
        raise DomainError(messages.LABEL_TAKEN.format(label=owner.label), status=CONFLICT, field="label")
    return label


def commit_or_taken(db: Session, label: str) -> None:
    """Two admins saving the same name at once: the unique index decides, and the loser gets the same sentence as a plain clash."""
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise DomainError(messages.LABEL_TAKEN.format(label=label), status=CONFLICT, field="label") from error


def create(db: Session, user: User, outlet_id: str, label: str, settings: dict[str, object], all_branches: bool) -> tuple[SalesChannel, SaveResult]:
    channel = SalesChannel(
        id=str(uuid.uuid4()),
        outlet_id=outlet_id,
        master_id=master_id.for_new_row(db, SalesChannel, SalesChannel.label, _checked_label(db, outlet_id, label, None), outlet_id),
        label=label,
        kind=KIND_THIRD_PARTY,
        position=repository.count_in(db, outlet_id),
        is_active=True,
        **{field: settings[field] for field in SETTINGS},
    )
    db.add(channel)
    result = spread(db, user, channel) if all_branches else ONLY_HERE
    commit_or_taken(db, label)
    db.refresh(channel)
    return channel, result


def update(db: Session, user: User, outlet_id: str, channel_id: str, changes: dict[str, object], all_branches: bool) -> tuple[SalesChannel, SaveResult]:
    channel = own(db, outlet_id, channel_id)
    given = {field: value for field, value in changes.items() if value is not None}
    if channel.kind == KIND_STORE:
        touches_fixed = any(field in given and given[field] != getattr(channel, field) for field in FIXED_FOR_STORE)
        if touches_fixed or given.get("is_active") is False:
            raise DomainError(messages.STORE_FIXED, status=CONFLICT)
        if all_branches:
            raise DomainError(messages.STORE_NOT_APPLIED, status=CONFLICT)
    label = given.get("label")
    if isinstance(label, str):
        _checked_label(db, outlet_id, label, channel.id)
    for field, value in given.items():
        setattr(channel, field, value)
    result = spread(db, user, channel) if all_branches else ONLY_HERE
    commit_or_taken(db, channel.label)
    db.refresh(channel)
    return channel, result


def spread(db: Session, user: User, source: SalesChannel) -> SaveResult:
    """The same name, prices and fees, number rule and on/off state at every other active branch: twins by master id are updated, missing ones made."""
    if user.locked_outlet_id:
        # A branch-bound account only ever writes its own branch.
        return ONLY_HERE
    targets = [outlet_id for outlet_id in branch_ids_in_scope(db, None) if outlet_id != source.outlet_id]
    by_branch: dict[str, list[SalesChannel]] = {outlet_id: [] for outlet_id in targets}
    for row in repository.in_branches(db, targets):
        by_branch[row.outlet_id].append(row)
    skipped: list[SkippedBranch] = []
    for outlet_id in targets:
        refused = _apply_to(db, source, outlet_id, by_branch[outlet_id])
        if refused is not None:
            skipped.append(refused)
    return SaveResult(branches=1 + len(targets) - len(skipped), skipped=tuple(skipped))


def _apply_to(db: Session, source: SalesChannel, outlet_id: str, rows: list[SalesChannel]) -> SkippedBranch | None:
    twin = next((row for row in rows if row.master_id == source.master_id), None)
    clash = next((row for row in rows if row.label.lower() == source.label.lower() and row is not twin), None)
    if clash is not None:
        return SkippedBranch(outlet_id, messages.APPLY_LABEL_TAKEN.format(label=clash.label))
    if twin is None:
        twin = SalesChannel(id=str(uuid.uuid4()), outlet_id=outlet_id, master_id=source.master_id, kind=KIND_THIRD_PARTY, position=len(rows))
        db.add(twin)
    twin.label = source.label
    for field in SETTINGS:
        setattr(twin, field, getattr(source, field))
    twin.is_active = source.is_active
    twin.logo_path = source.logo_path
    return None
