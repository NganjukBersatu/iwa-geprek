"""Shift tetap: satu aturan per karyawan (shift dan hari libur mingguan) yang mengisi jadwal ke depan tanpa memilih tanggal (keputusan user, 23 Desember 2026).

Revision ID: o5j7l9n1i34e
Revises: n4i6k8m0h23d
Create Date: 2026-12-23 10:00:00.000000

Jadwal dan libur yang diisi aturan ditandai is_regular, supaya hari yang diatur sendiri tidak ikut terganti saat aturannya berubah.
Kolom baru bernilai bawaan false, jadi baris lama dianggap diatur sendiri. Down membuang tabel dan kolomnya; jadwal yang sudah terisi tetap ada.
"""
from collections.abc import Sequence

from alembic import op

revision: str = 'o5j7l9n1i34e'
down_revision: str | Sequence[str] | None = 'n4i6k8m0h23d'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMEOUTS = ("SET LOCAL lock_timeout = '1s'", "SET LOCAL statement_timeout = '60s'")

UPGRADE = (
    """
    CREATE TABLE IF NOT EXISTS regular_shifts (
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(),
        filled_through date NOT NULL,
        user_id varchar NOT NULL,
        days_off smallint[] NOT NULL DEFAULT '{}',
        CONSTRAINT pk_regular_shifts PRIMARY KEY (user_id),
        CONSTRAINT fk_regular_shifts_user_id_users FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
        CONSTRAINT check_regular_shifts_days_off_values CHECK (days_off <@ ARRAY[0, 1, 2, 3, 4, 5, 6]::smallint[] AND cardinality(days_off) <= 6)
    )
    """,
    "CREATE INDEX IF NOT EXISTS index_regular_shifts_on_filled_through ON regular_shifts (filled_through)",
    """
    CREATE TABLE IF NOT EXISTS regular_shift_codes (
        user_id varchar NOT NULL,
        shift_code_id varchar NOT NULL,
        CONSTRAINT pk_regular_shift_codes PRIMARY KEY (user_id, shift_code_id),
        CONSTRAINT fk_regular_shift_codes_user_id_regular_shifts FOREIGN KEY (user_id) REFERENCES regular_shifts (user_id) ON DELETE CASCADE,
        CONSTRAINT fk_regular_shift_codes_shift_code_id_shift_codes FOREIGN KEY (shift_code_id) REFERENCES shift_codes (id) ON DELETE CASCADE
    )
    """,
    "CREATE INDEX IF NOT EXISTS index_regular_shift_codes_on_shift_code_id ON regular_shift_codes (shift_code_id)",
    "ALTER TABLE schedules ADD COLUMN IF NOT EXISTS is_regular boolean NOT NULL DEFAULT false",
    "ALTER TABLE day_offs ADD COLUMN IF NOT EXISTS is_regular boolean NOT NULL DEFAULT false",
)

DOWNGRADE = (
    "ALTER TABLE day_offs DROP COLUMN IF EXISTS is_regular",
    "ALTER TABLE schedules DROP COLUMN IF EXISTS is_regular",
    "DROP TABLE IF EXISTS regular_shift_codes",
    "DROP TABLE IF EXISTS regular_shifts",
)


def upgrade() -> None:
    for statement in (*TIMEOUTS, *UPGRADE):
        op.execute(statement)


def downgrade() -> None:
    for statement in (*TIMEOUTS, *DOWNGRADE):
        op.execute(statement)
