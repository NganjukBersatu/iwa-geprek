"""Batas lonjakan pemakaian per bahan tidak langsung, diisi pengelola (keputusan user, 22 Desember 2026).

Revision ID: m3h5j7l9g12c
Revises: l2g4i6k8f01b
Create Date: 2026-12-22 17:00:00.000000

Satu kolom kosong ditambah, jadi tabel tidak ditulis ulang dan bahan lama tidak diperiksa sampai pengelola mengisinya. CHECK dibuat NOT VALID lalu divalidasi
terpisah; karena semua nilai masih kosong, validasinya cepat. Setiap langkah aman diulang. Down membuang CHECK dan kolomnya.
"""
from collections.abc import Sequence

from alembic import op

revision: str = 'm3h5j7l9g12c'
down_revision: str | Sequence[str] | None = 'l2g4i6k8f01b'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMEOUTS = ("SET LOCAL lock_timeout = '1s'", "SET LOCAL statement_timeout = '60s'")
CHECK = 'check_ingredients_usage_spike_limit_range'


def upgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    op.execute('ALTER TABLE ingredients ADD COLUMN IF NOT EXISTS usage_spike_limit NUMERIC(6, 2)')
    op.execute(
        f"""DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = '{CHECK}') THEN
                ALTER TABLE ingredients ADD CONSTRAINT {CHECK} CHECK (usage_spike_limit IS NULL OR usage_spike_limit BETWEEN 1 AND 1000) NOT VALID;
            END IF;
        END $$"""
    )
    op.execute(f'ALTER TABLE ingredients VALIDATE CONSTRAINT {CHECK}')


def downgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    op.execute(f'ALTER TABLE ingredients DROP CONSTRAINT IF EXISTS {CHECK}')
    op.execute('ALTER TABLE ingredients DROP COLUMN IF EXISTS usage_spike_limit')
