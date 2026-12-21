"""A sales source's logo, shared by the same source at every branch the admin may write, since a platform's logo never differs per branch."""
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import uploads
from app.core.errors import CONFLICT, DomainError
from app.core.orders.sales_channels import KIND_STORE
from app.core.uploads import UploadedFile
from app.models.sales_channel import SalesChannel
from app.models.user import User
from web.management.sales_channels import messages, repository, service
from web.management.sales_channels.constants import LOGO_FOLDER
from web.management.sales_channels.upload import RULE


def _family(db: Session, user: User, channel_id: str) -> tuple[SalesChannel, list[SalesChannel]]:
    channel = service.get(db, user.locked_outlet_id, channel_id)
    if channel.kind == KIND_STORE:
        raise DomainError(messages.STORE_FIXED, status=CONFLICT)
    twins = [] if user.locked_outlet_id else repository.twins_of(db, channel.master_id, channel.outlet_id)
    return channel, [channel, *twins]


def _set(db: Session, family: list[SalesChannel], path: str | None) -> None:
    previous = {row.logo_path for row in family if row.logo_path}
    for row in family:
        row.logo_path = path
    db.commit()
    # Berkas lama dibuang hanya bila tidak ada cabang lain yang masih memakainya.
    for old in previous - {path}:
        if not db.scalar(select(func.count(SalesChannel.id)).where(SalesChannel.logo_path == old)):
            uploads.discard(db, old)


def replace(db: Session, user: User, channel_id: str, image: UploadedFile) -> SalesChannel:
    channel, family = _family(db, user, channel_id)
    path = f"{LOGO_FOLDER}/{channel.master_id}/{uuid.uuid4()}{image.extension}"
    uploads.store(db, path, image, RULE)
    _set(db, family, path)
    db.refresh(channel)
    return channel


def remove(db: Session, user: User, channel_id: str) -> SalesChannel:
    channel, family = _family(db, user, channel_id)
    _set(db, family, None)
    db.refresh(channel)
    return channel
