from datetime import date
from decimal import Decimal

from pydantic import Field

from web.management.reports.sales.response import ResponseModel


class CashierRowOut(ResponseModel):
    cashier_id: str
    username: str
    transaction_count: int
    voided_count: int
    sales_total: Decimal
    cash_total: Decimal
    non_cash_total: Decimal = Field(description="Paid into the bank account; online sales are not in it")
    online_total: Decimal = Field(description="Online sales, paid out by the platform")
    expense_total: Decimal
    session_count: int
    difference_total: Decimal


class CashierReportOut(ResponseModel):
    start: date
    end: date
    cashiers: list[CashierRowOut]
