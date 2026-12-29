"""One row per cash session with its reconciliation; the session history screen and the tablet's own history both read it."""
from datetime import date, datetime
from decimal import Decimal

from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.branches import outlet_names
from app.core.finance.session_totals import MethodCheck, SessionTotals, expected_cash, method_checks, totals_for
from app.core.money import decimal_of
from app.models.cash_session import CashSession, CashSessionStatus


class MethodActualIn(BaseModel):
    label: str = Field(min_length=1, max_length=100)
    amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class DenominationCount(BaseModel):
    # "cash" untuk sesi biasa; tiga lainnya untuk sesi beruang belanja.
    part: Literal["cash", "float", "shopping", "revenue"]
    value: int = Field(ge=50, le=100_000)
    coin: bool
    quantity: int = Field(ge=1, le=99_999)


class MethodCheckOut(BaseModel):
    label: str
    recorded: Decimal
    # Kosong bila belum dicek.
    actual: Decimal | None


class SessionHistoryRowOut(BaseModel):
    id: str
    outlet_id: str
    cashier_username: str
    outlet_name: str | None
    shift_code: str | None
    shift_code_color: str | None
    running: bool
    # Opened with the three money parts, so its actual cash cannot be corrected as one figure.
    three_parts: bool
    opened_at: datetime
    closed_at: datetime | None
    business_day: date
    opening_cash: Decimal
    revenue: Decimal
    cash_revenue: Decimal
    non_cash_revenue: Decimal
    online_revenue: Decimal
    expenses: Decimal
    drawer_expenses: Decimal
    other_fund_expenses: Decimal
    shopping_fund_used: Decimal
    transactions: int
    voided_transactions: int
    expected_cash: Decimal
    # Omzet yang semestinya di tangan: tunai dikurangi belanja laci dan dana belanja (SessionTotals.expected_revenue).
    expected_revenue: Decimal
    # Omzet yang dihitung kasir saat tutup; hanya sesi tiga bagian yang mengisinya.
    actual_revenue: Decimal | None = None
    # Empty while the session is still running.
    actual_cash: Decimal | None
    difference: Decimal | None
    note: str | None
    # Cek non-tunai per metode yang diisi manual; kosong bila tidak dicek.
    method_checks: list[MethodCheckOut] = Field(default_factory=list)
    cash_count: list[DenominationCount] = Field(default_factory=list)


def row_out(session: CashSession, username: str, branch: str | None, totals: SessionTotals, checks: list[MethodCheck] | None = None) -> SessionHistoryRowOut:
    return SessionHistoryRowOut(
        id=session.id,
        outlet_id=session.outlet_id,
        cashier_username=username,
        outlet_name=branch,
        shift_code=session.shift_code,
        shift_code_color=session.shift_code_color,
        running=session.status == CashSessionStatus.OPEN,
        three_parts=session.planned_shopping is not None,
        opened_at=session.opened_at,
        closed_at=session.closed_at,
        business_day=session.business_day,
        opening_cash=decimal_of(session.opening_cash),
        revenue=totals.revenue,
        cash_revenue=totals.cash_revenue,
        non_cash_revenue=totals.non_cash_revenue,
        online_revenue=totals.online_revenue,
        expenses=totals.expenses,
        drawer_expenses=totals.drawer_expenses,
        other_fund_expenses=totals.other_fund_expenses,
        shopping_fund_used=totals.shopping_fund_used,
        transactions=totals.transactions,
        voided_transactions=totals.voided_transactions,
        expected_cash=expected_cash(session, totals),
        expected_revenue=totals.expected_revenue,
        actual_revenue=session.actual_revenue,
        actual_cash=session.actual_cash,
        difference=session.difference,
        note=session.note,
        cash_count=session.cash_count or [],
        method_checks=[MethodCheckOut(label=c.label, recorded=c.recorded, actual=c.actual) for c in checks or []],
    )


def rows_of(db: Session, found: list[tuple[CashSession, str]]) -> list[SessionHistoryRowOut]:
    """Sessions paired with their cashier's username, with every figure and branch name read in three queries for the whole page."""
    totals = totals_for(db, [session.id for session, _ in found])
    branches = outlet_names(db, (session.outlet_id for session, _ in found))
    checks = method_checks(db, [session.id for session, _ in found])
    return [row_out(session, username, branches.get(session.outlet_id), totals[session.id], checks.get(session.id)) for session, username in found]
