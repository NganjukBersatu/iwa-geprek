"""Shift tetap per hari: tiap hari bisa berisi shift yang berbeda, dan polanya bisa berganti antarminggu (keputusan user, 23 Desember 2026).

Revision ID: p6k8m0o2j45f
Revises: o5j7l9n1i34e
Create Date: 2026-12-23 14:00:00.000000

Aturan lama disalin ke setiap hari kerjanya dalam siklus satu minggu, jadi hasilnya sama. Down menggabungkan kembali shift setiap hari
menjadi satu daftar, sehingga perbedaan antarhari dan antarminggu hilang dari aturannya; jadwal yang sudah terisi tidak berubah.
"""
from collections.abc import Sequence

from alembic import op

revision: str = 'p6k8m0o2j45f'
down_revision: str | Sequence[str] | None = 'o5j7l9n1i34e'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMEOUTS = ("SET LOCAL lock_timeout = '1s'", "SET LOCAL statement_timeout = '60s'")

UPGRADE = (
    "ALTER TABLE regular_shifts ADD COLUMN cycle_start date",
    "ALTER TABLE regular_shifts ADD COLUMN cycle_days smallint NOT NULL DEFAULT 7",
    "UPDATE regular_shifts SET cycle_start = date_trunc('week', filled_through)::date",
    "ALTER TABLE regular_shifts ALTER COLUMN cycle_start SET NOT NULL",
    "ALTER TABLE regular_shifts ALTER COLUMN cycle_days DROP DEFAULT",
    "ALTER TABLE regular_shifts DROP CONSTRAINT check_regular_shifts_days_off_values",
    """
    ALTER TABLE regular_shifts
        ADD CONSTRAINT check_regular_shifts_cycle_days CHECK (cycle_days > 0),
        ADD CONSTRAINT check_regular_shifts_days_off_values CHECK (0 <= ALL (days_off) AND cycle_days > ALL (days_off) AND cardinality(days_off) < cycle_days)
    """,
    "ALTER TABLE regular_shift_codes ADD COLUMN day_index smallint NOT NULL DEFAULT 0",
    "ALTER TABLE regular_shift_codes DROP CONSTRAINT pk_regular_shift_codes",
    "ALTER TABLE regular_shift_codes ADD CONSTRAINT pk_regular_shift_codes PRIMARY KEY (user_id, day_index, shift_code_id)",
    """
    INSERT INTO regular_shift_codes (user_id, shift_code_id, day_index)
    SELECT code.user_id, code.shift_code_id, day
    FROM regular_shift_codes code
    JOIN regular_shifts rule ON rule.user_id = code.user_id
    CROSS JOIN generate_series(1, 6) AS day
    WHERE day <> ALL (rule.days_off)
    """,
    "DELETE FROM regular_shift_codes code USING regular_shifts rule WHERE rule.user_id = code.user_id AND code.day_index = 0 AND 0 = ANY (rule.days_off)",
    "ALTER TABLE regular_shift_codes ALTER COLUMN day_index DROP DEFAULT",
    "ALTER TABLE regular_shift_codes ADD CONSTRAINT check_regular_shift_codes_day_index CHECK (day_index >= 0)",
)

DOWNGRADE = (
    """
    DELETE FROM regular_shift_codes later USING regular_shift_codes first
    WHERE first.user_id = later.user_id AND first.shift_code_id = later.shift_code_id AND first.day_index < later.day_index
    """,
    "ALTER TABLE regular_shift_codes DROP CONSTRAINT pk_regular_shift_codes",
    "ALTER TABLE regular_shift_codes DROP COLUMN day_index",
    "ALTER TABLE regular_shift_codes ADD CONSTRAINT pk_regular_shift_codes PRIMARY KEY (user_id, shift_code_id)",
    "ALTER TABLE regular_shifts DROP CONSTRAINT check_regular_shifts_days_off_values",
    "UPDATE regular_shifts SET days_off = (ARRAY(SELECT day FROM unnest(days_off) AS day WHERE day < 7 ORDER BY day))[1:6]",
    """
    ALTER TABLE regular_shifts
        ADD CONSTRAINT check_regular_shifts_days_off_values CHECK (days_off <@ ARRAY[0, 1, 2, 3, 4, 5, 6]::smallint[] AND cardinality(days_off) <= 6)
    """,
    "ALTER TABLE regular_shifts DROP COLUMN cycle_days",
    "ALTER TABLE regular_shifts DROP COLUMN cycle_start",
)


def upgrade() -> None:
    for statement in (*TIMEOUTS, *UPGRADE):
        op.execute(statement)


def downgrade() -> None:
    for statement in (*TIMEOUTS, *DOWNGRADE):
        op.execute(statement)
