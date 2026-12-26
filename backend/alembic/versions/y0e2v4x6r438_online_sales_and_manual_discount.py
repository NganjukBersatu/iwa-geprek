"""platform sales and typed discounts on orders

Revision ID: y0e2v4x6r438
Revises: p6k8m0o2j45f
Create Date: 2026-12-27 04:00:00.000000

Only nullable columns are added, so the running version keeps working. The order code of a source is unique per branch among valid sales, which is what stops
one platform order from being recorded twice. Every step looks first; down does nothing, because dropping the columns would erase recorded sales.
"""
from typing import Sequence, Union

from alembic import op

from app.core import concurrent_indexes
from app.core.concurrent_indexes import ConcurrentIndex

revision: str = 'y0e2v4x6r438'
down_revision: Union[str, Sequence[str], None] = 'p6k8m0o2j45f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TIMEOUTS = ("SET LOCAL lock_timeout = '1s'", "SET LOCAL statement_timeout = '180s'")

COLUMNS = (
    'discount_type varchar(8)',
    'discount_value numeric(12, 2)',
    'discount_purpose varchar(20)',
    'discount_note varchar(255)',
    'sales_channel_id text',
    'sales_channel_label varchar(40)',
    'external_ref varchar(40)',
    'channel_menu_value numeric(12, 2)',
)

FOREIGN_KEY = """
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE connamespace = current_schema()::regnamespace AND conname = 'fk_orders_sales_channel_id') THEN
            ALTER TABLE orders ADD CONSTRAINT fk_orders_sales_channel_id FOREIGN KEY (sales_channel_id) REFERENCES sales_channels(id) ON DELETE RESTRICT NOT VALID;
        END IF;
    END $$;
"""

CONCURRENT_INDEXES = (
    ConcurrentIndex(
        'unique_orders_outlet_id_sales_channel_id_external_ref',
        'ON orders (outlet_id, sales_channel_id, upper(external_ref)) WHERE external_ref IS NOT NULL AND voided_at IS NULL',
        unique=True,
    ),
    ConcurrentIndex('index_orders_on_sales_channel_id', 'ON orders (sales_channel_id) WHERE sales_channel_id IS NOT NULL'),
)


def upgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    for column in COLUMNS:
        op.execute(f'ALTER TABLE orders ADD COLUMN IF NOT EXISTS {column}')
    op.execute(FOREIGN_KEY)
    op.execute('ALTER TABLE orders VALIDATE CONSTRAINT fk_orders_sales_channel_id')
    concurrent_indexes.build(CONCURRENT_INDEXES)


def downgrade() -> None:
    pass
