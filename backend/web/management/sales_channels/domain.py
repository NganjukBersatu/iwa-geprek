from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class SkippedBranch:
    outlet_id: str
    reason: str


@dataclass(frozen=True)
class SaveResult:
    """How many branches hold the saved settings, counting its own, and the branches left alone with the reason."""

    branches: int
    skipped: tuple[SkippedBranch, ...]


ONLY_HERE = SaveResult(branches=1, skipped=())


@dataclass(frozen=True)
class MenuPrice:
    menu_id: str
    name: str
    category_name: str | None
    branch_price: Decimal
    auto_price: Decimal
    custom_price: Decimal | None
