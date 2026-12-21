"""Harga dan potongan per sumber penjualan: kenaikan harga, pembulatan, biaya tetap per pesanan, dan PPN atas komisi (keputusan user, 22 Desember 2026).

Revision ID: l2g4i6k8f01b
Revises: k1f3h5j7e90a
Create Date: 2026-12-22 18:00:00.000000

Hanya menambah kolom bernilai bawaan 0, jadi baris lama tetap sah dan kode lama tetap berjalan. Sumber Outlet wajib bernilai 0 di semua kolom baru
lewat CHECK terpisah. Migrasi j0e2g4i6d89f sudah dijalankan di database lokal dan k1f3h5j7e90a sudah dirantai di atasnya, jadi kolom ini dipisah
ke berkas baru alih-alih digabung. Down membuang kolom dan CHECK-nya.
"""
from collections.abc import Sequence

from alembic import op

revision: str = 'l2g4i6k8f01b'
down_revision: str | Sequence[str] | None = 'k1f3h5j7e90a'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMEOUTS = ("SET LOCAL lock_timeout = '1s'", "SET LOCAL statement_timeout = '60s'")

COLUMNS = """
ALTER TABLE sales_channels
    ADD COLUMN IF NOT EXISTS price_markup_percent numeric(6, 3) NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS commission_tax_percent numeric(6, 3) NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS price_rounding numeric(12, 2) NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS fixed_fee numeric(12, 2) NOT NULL DEFAULT 0
"""

CHECKS = (
    ("check_sales_channels_price_markup_percent_range", "price_markup_percent >= 0 AND price_markup_percent <= 100"),
    ("check_sales_channels_commission_tax_percent_range", "commission_tax_percent >= 0 AND commission_tax_percent <= 100"),
    ("check_sales_channels_price_rounding_range", "price_rounding >= 0 AND price_rounding <= 100000"),
    ("check_sales_channels_fixed_fee_range", "fixed_fee >= 0 AND fixed_fee <= 1000000"),
    (
        "check_sales_channels_store_pricing",
        "kind <> 'store' OR (price_markup_percent = 0 AND commission_tax_percent = 0 AND price_rounding = 0 AND fixed_fee = 0)",
    ),
)


def _add_check(name: str, condition: str) -> str:
    return f"""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE connamespace = current_schema()::regnamespace AND conname = '{name}') THEN
            ALTER TABLE sales_channels ADD CONSTRAINT {name} CHECK ({condition}) NOT VALID;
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


def downgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    for name, _ in CHECKS:
        op.execute(f"ALTER TABLE sales_channels DROP CONSTRAINT IF EXISTS {name}")
    op.execute(
        "ALTER TABLE sales_channels DROP COLUMN IF EXISTS price_markup_percent, DROP COLUMN IF EXISTS commission_tax_percent, "
        "DROP COLUMN IF EXISTS price_rounding, DROP COLUMN IF EXISTS fixed_fee"
    )
