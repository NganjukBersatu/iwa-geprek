"""Konversi jumlah bahan antarsatuan sekelompok (gram dan kg, ml dan liter); stok selalu disimpan dalam satuan bahan itu sendiri."""
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.core.ingredients import messages
from app.models.category import Unit

# Sama dengan kolom jumlah bahan: NUMERIC(12, 3).
QUANTITY_STEP = Decimal("0.001")
QUANTITY_LIMIT = Decimal("1000000000")


@dataclass(frozen=True)
class UnitRule:
    name: str
    dimension: str | None
    base_factor: Decimal | None


def converted(quantity: Decimal, source: UnitRule, target: UnitRule, field: str | None = None) -> Decimal:
    """Jumlah dalam satuan `source` menjadi jumlah dalam satuan `target`; tidak pernah dibulatkan diam-diam."""
    if source == target:
        return quantity
    convertible = source.dimension is not None and source.dimension == target.dimension and source.base_factor and target.base_factor
    if not convertible:
        raise DomainError(messages.UNIT_NOT_CONVERTIBLE.format(source=source.name, target=target.name), field=field)
    result = quantity * source.base_factor / target.base_factor
    if result != result.quantize(QUANTITY_STEP):
        raise DomainError(messages.UNIT_TOO_PRECISE.format(target=target.name), field=field)
    if abs(result) >= QUANTITY_LIMIT:
        raise DomainError(messages.UNIT_TOO_LARGE.format(target=target.name), field=field)
    return result.quantize(QUANTITY_STEP)


def into(db: Session, quantity: Decimal, source_unit_id: str | None, target_unit_id: str | None, field: str | None = None) -> Decimal:
    """Satuan sumber kosong atau sama dengan satuan bahan berarti jumlahnya sudah dalam satuan bahan."""
    if not source_unit_id or source_unit_id == target_unit_id:
        return quantity
    rules = {
        row.id: UnitRule(row.name, row.dimension, row.base_factor)
        for row in db.scalars(select(Unit).where(Unit.id.in_([source_unit_id, target_unit_id or ""]))).all()
    }
    if source_unit_id not in rules or target_unit_id not in rules:
        raise DomainError(messages.UNIT_NOT_FOUND, field=field)
    return converted(quantity, rules[source_unit_id], rules[target_unit_id], field)
