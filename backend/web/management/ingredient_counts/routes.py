"""HTTP surface of the stock count; every rule lives in the service."""
from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import TypeAdapter
from sqlalchemy.orm import Session

from app.core import cache
from app.core.ingredients import count_drafts as drafts
from app.core.ingredients import counts
from app.core.auth import readable_outlet_id, require_gate, require_permission, writable_outlet_id
from app.core.branches import outlet_name, outlet_names
from app.core.database import get_db
from app.core.errors import DomainError
from app.core.sorting import Sort
from app.models.ingredient import IngredientCount
from app.models.user import User
from web.management.ingredient_counts import repository, service
from web.management.ingredient_counts.constants import SHEET_GATE, DEFAULT_LIMIT, MAX_LIMIT, PERMISSION_CORRECT, PERMISSION_COUNT, PERMISSION_VIEW
from web.management.ingredient_counts.domain import CountDraft, CountLine
from web.management.ingredient_counts.schemas import CountCloseIn, CountDetailOut, CountDraftIn, CountDraftOut, CountLinesIn, CountOut, DraftLineOut
from web.management.ingredient_counts.sheet import count_sheet, live_sheet
from web.management.reports.inventory.ingredient_stock import service as stock
from web.management.reports.inventory.ingredient_stock.mappers import ingredient_stock_out
from web.management.reports.inventory.ingredient_stock.schemas import IngredientStockOut

router = APIRouter(prefix="/ingredient-counts", tags=["web-ingredient-counts"])

COUNTS = TypeAdapter(list[CountOut])
DETAIL = TypeAdapter(CountDetailOut)


@contextmanager
def _domain_errors() -> Iterator[None]:
    """A business rule that rejects the request becomes the HTTP answer the screen reads."""
    try:
        yield
    except DomainError as error:
        raise HTTPException(status_code=error.status, detail=error.message) from error


def _out(count: IngredientCount, user_name: str | None, total: int, branch_name: str) -> CountOut:
    return CountOut(id=count.id, outlet_id=count.outlet_id, outlet_name=branch_name, start=count.period_start, end=count.period_end, note=count.note, user_name=user_name, ingredient_count=total, source=count.source, created_at=count.created_at)


def _detail(db: Session, count_id: str) -> CountDetailOut:
    count, name, total = repository.summary_of(db, count_id)
    report = ingredient_stock_out(count_sheet(db, count))
    base = _out(count, name, total, outlet_name(db, count.outlet_id) or "")
    return CountDetailOut(**base.model_dump(), report=report, latest=repository.is_latest(db, count))


@router.get("/draft", response_model=CountDraftOut)
def read_draft(
    outlet_id: str = Depends(writable_outlet_id),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(PERMISSION_COUNT)),
):
    """The counted figures typed for this branch and not closed yet; never cached, since another screen may have just written one."""
    lines = [DraftLineOut(ingredient_id=entry.ingredient_id, counted=entry.counted, user_name=entry.user_name, updated_at=entry.updated_at) for entry in drafts.read(db, outlet_id)]
    return CountDraftOut(lines=lines)


@router.put("/draft", status_code=status.HTTP_204_NO_CONTENT)
def save_draft(
    body: CountDraftIn,
    outlet_id: str = Depends(writable_outlet_id),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_COUNT)),
):
    with _domain_errors():
        drafts.save(db, user, outlet_id, [drafts.DraftLine(line.ingredient_id, line.counted) for line in body.lines])
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/sheet", response_model=IngredientStockOut)
def sheet(
    sort: Sort = None,
    outlet_id: str = Depends(writable_outlet_id),
    db: Session = Depends(get_db),
    _: User = Depends(require_gate(SHEET_GATE)),
):
    """Lembar opname dari stok yang berjalan; tidak di-cache karena Stok Akhir harus sama dengan saldo saat ini."""
    return ingredient_stock_out(stock.sorted_report(live_sheet(db, outlet_id), sort))


@router.get("", response_model=list[CountOut])
def list_counts(
    sort: Sort = None,
    source: str | None = Query(None, pattern="^(web|tablet)$", description="Only the counts closed from this place"),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    outlet_id: str | None = Depends(readable_outlet_id),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(PERMISSION_VIEW)),
):
    def build() -> list[CountOut]:
        counts = repository.list_counts(db, outlet_id, sort, limit, source)
        names = outlet_names(db, [count.outlet_id for count, _, _ in counts])
        return [_out(count, name, total, names.get(count.outlet_id, "")) for count, name, total in counts]

    return cache.read("web.ingredient-counts", (outlet_id, sort, limit, source), build, COUNTS, cache.LIST_SECONDS)


@router.post("", response_model=CountDetailOut, status_code=status.HTTP_201_CREATED)
def close_count(
    body: CountCloseIn,
    outlet_id: str = Depends(writable_outlet_id),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_COUNT)),
):
    draft = CountDraft(body.note, [CountLine(line.ingredient_id, line.counted) for line in body.lines])
    with _domain_errors():
        count = service.close(db, user, outlet_id, draft)
    return _detail(db, count.id)


@router.get("/{count_id}", response_model=CountDetailOut)
def count_detail(
    count_id: str,
    outlet_id: str | None = Depends(readable_outlet_id),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(PERMISSION_VIEW)),
):
    def build() -> CountDetailOut:
        with _domain_errors():
            service.get(db, outlet_id, count_id)
        return _detail(db, count_id)

    return cache.read("web.ingredient-counts.detail", (outlet_id, count_id), build, DETAIL, cache.LIST_SECONDS)


@router.delete("/{count_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_count(
    count_id: str,
    outlet_id: str | None = Depends(readable_outlet_id),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(PERMISSION_CORRECT)),
):
    with _domain_errors():
        service.cancel(db, outlet_id, count_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{count_id}/lines", response_model=CountDetailOut)
def set_lines(
    count_id: str,
    body: CountLinesIn,
    outlet_id: str | None = Depends(readable_outlet_id),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(PERMISSION_CORRECT)),
):
    """Mengoreksi jumlah fisik opname terakhir cabang; stok bahan ikut menyesuaikan."""
    with _domain_errors():
        service.set_lines(db, user, outlet_id, count_id, [CountLine(line.ingredient_id, line.counted) for line in body.lines])
    return _detail(db, count_id)
