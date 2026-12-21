"""Pengajuan tutup periode stok opname: diajukan dari tablet cabang, diputus admin di web; satu pintu untuk keduanya."""
from datetime import date

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.ingredients import openings
from app.core.clock import now
from app.core.errors import DomainError
from app.models.ingredient import REQUEST_CLOSED, REQUEST_PENDING, IngredientCountRequest
from app.models.user import User

NOT_FOUND = 404
CONFLICT = 409
ALREADY_PENDING = "Pengajuan tutup periode cabang ini masih menunggu admin."
REQUEST_NOT_FOUND = "Pengajuan tidak ditemukan"
ALREADY_DECIDED = "Pengajuan ini sudah diputus."


def submit(db: Session, user: User, outlet_id: str, note: str | None) -> IngredientCountRequest:
    """Satu pintu pengajuan dari tablet dan web; indeks unik parsial di database menjadi wasit bila dua pengajuan datang bersamaan."""
    period_start = openings.running_start(db, outlet_id)
    if db.scalar(select(IngredientCountRequest.id).where(IngredientCountRequest.outlet_id == outlet_id, IngredientCountRequest.status == REQUEST_PENDING)):
        raise DomainError(ALREADY_PENDING, status=CONFLICT)
    request = IngredientCountRequest(outlet_id=outlet_id, period_start=period_start, note=(note or "").strip() or None, requested_by=user.id)
    db.add(request)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise DomainError(ALREADY_PENDING, status=CONFLICT) from error
    return request


def latest(db: Session, outlet_id: str, period_start: date) -> IngredientCountRequest | None:
    """Pengajuan terakhir untuk periode berjalan cabang ini, apa pun keputusannya."""
    return db.scalars(
        select(IngredientCountRequest)
        .where(IngredientCountRequest.outlet_id == outlet_id, IngredientCountRequest.period_start == period_start)
        .order_by(IngredientCountRequest.created_at.desc(), IngredientCountRequest.id.desc())
        .limit(1)
    ).first()


def shown(db: Session, outlet_id: str, period_start: date) -> IngredientCountRequest | None:
    """Yang ditampilkan di tablet: pengajuan yang masih menunggu apa pun periodenya, jadi tidak hilang bila awal periode bergeser; selain itu pengajuan terakhir periode berjalan."""
    waiting = db.scalars(
        select(IngredientCountRequest)
        .where(IngredientCountRequest.outlet_id == outlet_id, IngredientCountRequest.status == REQUEST_PENDING)
        .order_by(IngredientCountRequest.created_at.desc(), IngredientCountRequest.id.desc())
        .limit(1)
    ).first()
    return waiting or latest(db, outlet_id, period_start)


def settle(db: Session, user: User, outlet_id: str, count_id: str) -> None:
    """Dipanggil di transaksi yang sama dengan penutupan periode: pengajuan cabang yang menunggu ikut selesai."""
    db.execute(
        update(IngredientCountRequest)
        .where(IngredientCountRequest.outlet_id == outlet_id, IngredientCountRequest.status == REQUEST_PENDING)
        .values(status=REQUEST_CLOSED, decided_by=user.id, decided_at=now(), count_id=count_id)
    )
