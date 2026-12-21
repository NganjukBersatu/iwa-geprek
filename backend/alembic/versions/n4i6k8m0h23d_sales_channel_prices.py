"""Harga menu per sumber penjualan: kenaikan dalam rupiah atau persen, pajak restoran, logo, dan harga khusus per menu (keputusan user, 22 Desember 2026).

Revision ID: n4i6k8m0h23d
Revises: m3h5j7l9g12c
Create Date: 2026-12-22 20:00:00.000000

Sumber menaikkan harga outlet dengan persen atau rupiah lalu membulatkannya ke atas; menu yang harganya diketik sendiri disimpan di
sales_channel_prices. Kolom baru bernilai bawaan, jadi baris lama tetap sah. Harga khusus ikut terhapus bila menunya dihapus (sama dengan
harga cabang), sedangkan sumbernya tidak pernah dihapus (RESTRICT). Down membuang tabel, kolom, dan CHECK-nya.
"""
from collections.abc import Sequence

from alembic import op

revision: str = 'n4i6k8m0h23d'
down_revision: str | Sequence[str] | None = 'm3h5j7l9g12c'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMEOUTS = ("SET LOCAL lock_timeout = '1s'", "SET LOCAL statement_timeout = '60s'")

COLUMNS = """
ALTER TABLE sales_channels
    ADD COLUMN IF NOT EXISTS includes_restaurant_tax boolean NOT NULL DEFAULT false,
    ADD COLUMN IF NOT EXISTS price_markup_amount numeric(12, 2) NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS price_markup_kind text NOT NULL DEFAULT 'percent',
    ADD COLUMN IF NOT EXISTS logo_path text
"""

CHECKS = (
    ("check_sales_channels_price_markup_kind_values", "price_markup_kind IN ('percent', 'amount')"),
    ("check_sales_channels_price_markup_amount_range", "price_markup_amount >= 0 AND price_markup_amount <= 1000000"),
    ("check_sales_channels_logo_path_length", "logo_path IS NULL OR char_length(logo_path) BETWEEN 1 AND 255"),
    ("check_sales_channels_store_markup", "kind <> 'store' OR (price_markup_amount = 0 AND NOT includes_restaurant_tax)"),
)

TABLE = """
CREATE TABLE IF NOT EXISTS sales_channel_prices (
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    price numeric(10, 2) NOT NULL,
    id text NOT NULL,
    sales_channel_id text NOT NULL,
    menu_item_id varchar NOT NULL,
    CONSTRAINT pk_sales_channel_prices PRIMARY KEY (id),
    CONSTRAINT check_sales_channel_prices_id_length CHECK (char_length(id) BETWEEN 1 AND 64),
    CONSTRAINT check_sales_channel_prices_price_range CHECK (price >= 0 AND price <= 100000000)
)
"""

INDEXES = (
    'CREATE UNIQUE INDEX IF NOT EXISTS unique_sales_channel_prices_sales_channel_id_menu_item_id ON sales_channel_prices (sales_channel_id, menu_item_id)',
    'CREATE INDEX IF NOT EXISTS index_sales_channel_prices_on_menu_item_id ON sales_channel_prices (menu_item_id)',
)

FOREIGN_KEYS = (
    ("fk_sales_channel_prices_sales_channel_id_sales_channels", "sales_channel_id", "sales_channels", "RESTRICT"),
    ("fk_sales_channel_prices_menu_item_id_menu_items", "menu_item_id", "menu_items", "CASCADE"),
)


def _add_check(name: str, condition: str) -> str:
    return f"""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE connamespace = current_schema()::regnamespace AND conname = '{name}') THEN
            ALTER TABLE sales_channels ADD CONSTRAINT {name} CHECK ({condition}) NOT VALID;
        END IF;
    END $$;
    """


def _add_foreign_key(name: str, column: str, target: str, on_delete: str) -> str:
    return f"""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE connamespace = current_schema()::regnamespace AND conname = '{name}') THEN
            ALTER TABLE sales_channel_prices ADD CONSTRAINT {name} FOREIGN KEY ({column}) REFERENCES {target}(id) ON DELETE {on_delete} NOT VALID;
        END IF;
    END $$;
    """


def upgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    op.execute(COLUMNS)
    for name, condition in CHECKS:
        op.execute(_add_check(name, condition))
        op.execute(f"ALTER TABLE sales_channels VALIDATE CONSTRAINT {name}")
    op.execute(TABLE)
    for statement in INDEXES:
        op.execute(statement)
    for name, column, target, on_delete in FOREIGN_KEYS:
        op.execute(_add_foreign_key(name, column, target, on_delete))
        op.execute(f"ALTER TABLE sales_channel_prices VALIDATE CONSTRAINT {name}")


def downgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    op.execute("DROP TABLE IF EXISTS sales_channel_prices")
    for name, _ in CHECKS:
        op.execute(f"ALTER TABLE sales_channels DROP CONSTRAINT IF EXISTS {name}")
    op.execute(
        "ALTER TABLE sales_channels DROP COLUMN IF EXISTS includes_restaurant_tax, DROP COLUMN IF EXISTS price_markup_amount, "
        "DROP COLUMN IF EXISTS price_markup_kind, DROP COLUMN IF EXISTS logo_path"
    )
