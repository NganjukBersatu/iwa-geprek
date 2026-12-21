"""Catatan opname boleh sampai 1.000 karakter (keputusan user, 22 Desember 2026).

Revision ID: h8c0e2g4b67d
Revises: g7b9d1f3a56c
Create Date: 2026-12-22 10:00:00.000000

VARCHAR(255) ke TEXT di PostgreSQL hanya mengubah katalog, jadi tabel tidak ditulis ulang; batasnya pindah ke CHECK yang dibuat NOT VALID lalu divalidasi terpisah.
Down membuang CHECK saja dan membiarkan kolom bertipe TEXT, karena kembali ke VARCHAR(255) gagal begitu ada catatan yang lebih panjang.
"""
from collections.abc import Sequence

from alembic import op

revision: str = 'h8c0e2g4b67d'
down_revision: str | Sequence[str] | None = 'g7b9d1f3a56c'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMEOUTS = ("SET LOCAL lock_timeout = '1s'", "SET LOCAL statement_timeout = '180s'")
CHECK_NAME = 'check_ingredient_counts_note_length'

ADD_CHECK = f"""
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'ingredient_counts'::regclass AND conname = '{CHECK_NAME}') THEN
        ALTER TABLE ingredient_counts ADD CONSTRAINT {CHECK_NAME} CHECK (char_length(note) <= 1000) NOT VALID;
    END IF;
END $$;
"""


def upgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    op.execute('ALTER TABLE ingredient_counts ALTER COLUMN note TYPE text')
    op.execute(ADD_CHECK)
    op.execute(f'ALTER TABLE ingredient_counts VALIDATE CONSTRAINT {CHECK_NAME}')


def downgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    op.execute(f'ALTER TABLE ingredient_counts DROP CONSTRAINT IF EXISTS {CHECK_NAME}')
