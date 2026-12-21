"""Tabel sumber penjualan per cabang (Outlet, GrabFood, ShopeeFood, GoFood, Voucher), dengan sumber Outlet untuk setiap cabang yang sudah ada.

Revision ID: j0e2g4i6d89f
Revises: i9d1f3h5c789
Create Date: 2026-12-22 14:00:00.000000

Sumber Outlet di semua cabang memakai satu master_id yang sama, supaya laporan lintas cabang mengenalnya sebagai sumber yang sama.
Down tanpa aksi: begitu pesanan mulai menunjuk sumber penjualan, menghapus tabel ini memutus riwayat penjualan.
"""
from collections.abc import Sequence

from alembic import op

revision: str = 'j0e2g4i6d89f'
down_revision: str | Sequence[str] | None = 'i9d1f3h5c789'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMEOUTS = ("SET LOCAL lock_timeout = '1s'", "SET LOCAL statement_timeout = '180s'")

TABLE = """
CREATE TABLE IF NOT EXISTS sales_channels (
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    position integer NOT NULL DEFAULT 0,
    needs_external_ref boolean NOT NULL DEFAULT false,
    is_active boolean NOT NULL DEFAULT true,
    commission_percent numeric(6, 3) NOT NULL DEFAULT 0,
    id text NOT NULL,
    outlet_id text NOT NULL,
    master_id text NOT NULL,
    label text NOT NULL,
    kind text NOT NULL,
    CONSTRAINT pk_sales_channels PRIMARY KEY (id),
    CONSTRAINT check_sales_channels_id_length CHECK (char_length(id) BETWEEN 1 AND 64),
    CONSTRAINT check_sales_channels_master_id_length CHECK (char_length(master_id) BETWEEN 1 AND 64),
    CONSTRAINT check_sales_channels_label_length CHECK (char_length(btrim(label)) BETWEEN 1 AND 40),
    CONSTRAINT check_sales_channels_kind_values CHECK (kind IN ('store', 'third_party')),
    CONSTRAINT check_sales_channels_commission_percent_range CHECK (commission_percent >= 0 AND commission_percent <= 100),
    CONSTRAINT check_sales_channels_position_range CHECK (position >= 0),
    CONSTRAINT check_sales_channels_store_rules CHECK (kind <> 'store' OR (commission_percent = 0 AND NOT needs_external_ref AND is_active))
)
"""

INDEXES = (
    'CREATE UNIQUE INDEX IF NOT EXISTS unique_sales_channels_outlet_id_label ON sales_channels (outlet_id, lower(label))',
    'CREATE UNIQUE INDEX IF NOT EXISTS unique_sales_channels_outlet_id_master_id ON sales_channels (outlet_id, master_id)',
    "CREATE UNIQUE INDEX IF NOT EXISTS unique_sales_channels_outlet_id_store ON sales_channels (outlet_id) WHERE kind = 'store'",
    'CREATE INDEX IF NOT EXISTS index_sales_channels_on_master_id ON sales_channels (master_id)',
)

FOREIGN_KEYS = (
    """
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE connamespace = current_schema()::regnamespace AND conname = 'fk_sales_channels_outlet_id_outlets') THEN
            ALTER TABLE sales_channels ADD CONSTRAINT fk_sales_channels_outlet_id_outlets FOREIGN KEY (outlet_id) REFERENCES outlets(id) ON DELETE RESTRICT NOT VALID;
        END IF;
    END $$;
    """,
    'ALTER TABLE sales_channels VALIDATE CONSTRAINT fk_sales_channels_outlet_id_outlets',
)

# Cabang yang sudah punya sumber Outlet dilewati, jadi aman diulang; master_id mengikuti sumber Outlet yang sudah ada bila ada.
STORE_ROWS = """
WITH shared AS (
    SELECT COALESCE((SELECT master_id FROM sales_channels WHERE kind = 'store' ORDER BY id LIMIT 1), gen_random_uuid()::text) AS master_id
)
INSERT INTO sales_channels (id, outlet_id, master_id, label, kind)
SELECT gen_random_uuid()::text, o.id, shared.master_id, 'Outlet', 'store'
FROM outlets o CROSS JOIN shared
WHERE NOT EXISTS (SELECT 1 FROM sales_channels s WHERE s.outlet_id = o.id AND s.kind = 'store')
"""


def upgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    op.execute(TABLE)
    for statement in INDEXES:
        op.execute(statement)
    for statement in FOREIGN_KEYS:
        op.execute(statement)
    op.execute(STORE_ROWS)


def downgrade() -> None:
    pass
