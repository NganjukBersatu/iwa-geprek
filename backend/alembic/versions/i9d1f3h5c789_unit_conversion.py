"""Satuan diberi kelompok dan faktor supaya jumlah yang diketik dalam satuan lain sekelompok dikonversi otomatis ke satuan bahan (keputusan user, 22 Desember 2026).

Revision ID: i9d1f3h5c789
Revises: h8c0e2g4b67d
Create Date: 2026-12-22 12:00:00.000000

Dua kolom kosong ditambah, jadi tabel tidak ditulis ulang. Satuan baku yang belum ada ditambahkan lagi (database yang dibuat tanpa migrasi standard_units hanya punya
sebagian), lalu kelompok dan faktor diisi untuk satuan baku menurut namanya tanpa membedakan huruf besar kecil; satuan buatan sendiri tetap kosong dan tidak bisa dikonversi.
Setiap langkah aman diulang. Down membuang kedua kolom; satuan yang ditambahkan dibiarkan karena bahan dan resep mungkin sudah memakainya.
"""
from collections.abc import Sequence

from alembic import op

revision: str = 'i9d1f3h5c789'
down_revision: str | Sequence[str] | None = 'h8c0e2g4b67d'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMEOUTS = ("SET LOCAL lock_timeout = '1s'", "SET LOCAL statement_timeout = '180s'")

# Nama, kelompok, dan berapa satuan terkecil kelompoknya dalam satu satuan ini; kemasan tidak punya isi tetap jadi tanpa kelompok.
STANDARD_UNITS = (
    ('gram', 'mass', '1'),
    ('kg', 'mass', '1000'),
    ('ml', 'volume', '1'),
    ('liter', 'volume', '1000'),
    ('pcs', 'count', '1'),
    ('pack', None, None),
    ('botol', None, None),
    ('kotak', None, None),
)

ADD_COLUMNS = (
    'ALTER TABLE units ADD COLUMN IF NOT EXISTS dimension TEXT',
    'ALTER TABLE units ADD COLUMN IF NOT EXISTS base_factor NUMERIC(18, 6)',
)

CHECKS = (
    ('check_units_dimension_enum', "dimension IS NULL OR dimension IN ('mass', 'volume', 'count')"),
    ('check_units_base_factor_positive', 'base_factor IS NULL OR base_factor > 0'),
    ('check_units_dimension_and_factor_together', '(dimension IS NULL) = (base_factor IS NULL)'),
)

ADD_CHECK = """
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'units'::regclass AND conname = '{name}') THEN
        ALTER TABLE units ADD CONSTRAINT {name} CHECK ({rule}) NOT VALID;
    END IF;
END $$;
"""

INSERT_MISSING = """
    INSERT INTO units (id, name)
    SELECT gen_random_uuid()::text, wanted.name
    FROM (VALUES {values}) AS wanted(name)
    WHERE NOT EXISTS (SELECT 1 FROM units existing WHERE lower(existing.name) = lower(wanted.name))
"""

FILL = "UPDATE units SET dimension = '{dimension}', base_factor = {factor} WHERE lower(name) = '{name}' AND dimension IS NULL"


def upgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    for statement in ADD_COLUMNS:
        op.execute(statement)
    for name, rule in CHECKS:
        op.execute(ADD_CHECK.format(name=name, rule=rule))
    op.execute(INSERT_MISSING.format(values=', '.join(f"('{name}')" for name, _dimension, _factor in STANDARD_UNITS)))
    for name, dimension, factor in STANDARD_UNITS:
        if dimension is not None:
            op.execute(FILL.format(name=name, dimension=dimension, factor=factor))
    for name, _rule in CHECKS:
        op.execute(f'ALTER TABLE units VALIDATE CONSTRAINT {name}')


def downgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    for name, _rule in CHECKS:
        op.execute(f'ALTER TABLE units DROP CONSTRAINT IF EXISTS {name}')
    op.execute('ALTER TABLE units DROP COLUMN IF EXISTS base_factor')
    op.execute('ALTER TABLE units DROP COLUMN IF EXISTS dimension')
