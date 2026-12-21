from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class CountLine:
    ingredient_id: str
    counted: Decimal


@dataclass(frozen=True)
class CountDraft:
    note: str | None
    lines: list[CountLine]
