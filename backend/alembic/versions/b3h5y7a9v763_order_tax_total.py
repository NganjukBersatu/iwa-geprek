"""keep the tax inside an order total apart

Revision ID: b3h5y7a9v763
Revises: a2g4x6z8u652
Create Date: 2026-12-30 01:00:00.000000

Tax is folded into the selling price, so reports counted it as revenue. The share of each order total that is tax is
now stored beside the total, and the tax inside each line's unit price beside that price. Existing orders keep 0: their tax percent at the time of sale was never recorded.
Safe to repeat; down removes the columns.
"""
from typing import Sequence, Union

from alembic import op

revision: str = 'b3h5y7a9v763'
down_revision: Union[str, Sequence[str], None] = 'a2g4x6z8u652'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '1s'")
    op.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS tax_total numeric(12, 2) NOT NULL DEFAULT 0")
    op.execute("ALTER TABLE order_items ADD COLUMN IF NOT EXISTS unit_tax numeric(12, 4) NOT NULL DEFAULT 0")


def downgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '1s'")
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS tax_total")
    op.execute("ALTER TABLE order_items DROP COLUMN IF EXISTS unit_tax")
