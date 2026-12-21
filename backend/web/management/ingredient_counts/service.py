"""Opname: hitungan fisik disimpan dan stok bahan yang dihitung disamakan dengannya; koreksi dan pembatalan opname yang sudah tersimpan."""
from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.core import stock_balances
from app.core.ingredients import counts
from app.core.ingredients.counts import CountedLine
from app.models.ingredient import INGREDIENT_ADJUSTMENT, IngredientCard, IngredientCount, IngredientCountChange, IngredientCountLine
from app.models.user import User
from web.management.ingredient_counts import messages, repository
from web.management.ingredient_counts.constants import CONFLICT, NOT_FOUND
from web.management.ingredient_counts.domain import CountDraft, CountLine


def close(db: Session, user: User, outlet_id: str, draft: CountDraft) -> IngredientCount:
    return counts.record(db, user, outlet_id, draft.note, [CountedLine(line.ingredient_id, line.counted) for line in draft.lines])


def get(db: Session, outlet_id: str | None, count_id: str) -> IngredientCount:
    count = repository.find(db, count_id)
    if count is None or (outlet_id and count.outlet_id != outlet_id):
        raise DomainError(messages.COUNT_NOT_FOUND, status=NOT_FOUND)
    return count


def _locked(db: Session, outlet_id: str | None, count_id: str) -> IngredientCount:
    """Dua admin yang mengoreksi hitungan yang sama bergantian, supaya tiap perubahan mencatat angka yang benar-benar diganti."""
    count = get(db, outlet_id, count_id)
    db.refresh(count, with_for_update=True)
    return count


def _change(count: IngredientCount, user: User, ingredient_id: str, name: str, action: str, old, new) -> IngredientCountChange:
    return IngredientCountChange(
        outlet_id=count.outlet_id,
        count_id=count.id,
        ingredient_id=ingredient_id,
        user_id=user.id,
        period_start=count.period_start,
        period_end=count.period_end,
        ingredient_name=name,
        action=action,
        old_counted=old,
        new_counted=new,
    )


def _editable(db: Session, count: IngredientCount) -> None:
    """Hanya opname terakhir cabang yang boleh diubah atau dibatalkan, karena opname sesudahnya sudah menyamakan stok dengan hitungan fisik baru."""
    # Kunci cabang diambil dulu supaya opname baru tidak tersimpan di antara pemeriksaan dan perubahan.
    counts.lock_branch(db, count.outlet_id)
    if not repository.is_latest(db, count):
        raise DomainError(messages.NOT_LATEST, status=CONFLICT)


def set_lines(db: Session, user: User, outlet_id: str | None, count_id: str, lines: list[CountLine]) -> IngredientCount:
    """Mengoreksi jumlah fisik bahan yang dihitung; kartu penyesuaian opname ikut dikoreksi sehingga stok bahan mengikuti angka baru."""
    count = _locked(db, outlet_id, count_id)
    _editable(db, count)
    if repository.has_reset_cards(db, count.id):
        raise DomainError(messages.LEGACY_COUNT, status=CONFLICT)
    ids = [line.ingredient_id for line in lines]
    if len(set(ids)) != len(ids):
        raise DomainError(messages.DUPLICATE_INGREDIENT)
    existing = repository.lines_of(db, count.id, ids)
    if len(existing) != len(ids):
        raise DomainError(messages.NOT_COUNTED)
    stock_balances.hold(db, ids)
    cards = repository.adjustment_cards(db, count.id, ids)
    for line in lines:
        current = existing[line.ingredient_id]
        if current.counted == line.counted:
            continue
        db.add(_change(count, user, current.ingredient_id, current.ingredient_name, "set", current.counted, line.counted))
        current.counted = line.counted
        _adjust(db, user, count, current, cards.get(line.ingredient_id))
    db.commit()
    return count


def _adjust(db: Session, user: User, count: IngredientCount, line: IngredientCountLine, card: IngredientCard | None) -> None:
    """Kartu penyesuaian disamakan dengan selisih baru; trigger saldo memindahkan stok sebesar perubahannya."""
    difference = line.counted - line.book_balance
    if card is None and difference != 0:
        db.add(IngredientCard(outlet_id=count.outlet_id, ingredient_id=line.ingredient_id, ingredient_name=line.ingredient_name, kind=INGREDIENT_ADJUSTMENT, qty=difference, count_id=count.id, user_id=user.id))
        return
    if card is None:
        return
    if difference == 0:
        db.delete(card)
        return
    card.qty = difference


def cancel(db: Session, outlet_id: str | None, count_id: str) -> None:
    """Membatalkan opname: kartu penyesuaiannya dibuang sehingga stok kembali seperti sebelum opname disimpan."""
    count = _locked(db, outlet_id, count_id)
    _editable(db, count)
    repository.delete_count(db, count)
    db.commit()
