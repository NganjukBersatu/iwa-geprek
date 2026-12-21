"""Jejak perubahan dan penghapusan catatan stok bahan manual (barang masuk, rusak, RnD, keluar manual), ditulis trigger database (keputusan user, 22 Desember 2026).

Revision ID: k1f3h5j7e90a
Revises: j0e2g4i6d89f
Create Date: 2026-12-22 16:00:00.000000

Trigger menulis satu baris setiap kali catatan diubah atau dihapus, dari web, tablet, maupun langsung di database, jadi jejaknya tidak bisa dilewati aplikasi.
Pengubahnya dibaca dari setelan koneksi app.user_id yang sudah dipasang setiap permintaan bersesi (sama dengan jejak uang). Catatan penjualan dan catatan hasil
opname dilewati karena keduanya sudah punya jejak sendiri. Hanya menambah tabel, fungsi, dan trigger; tidak ada data lama yang diubah. Down membuang ketiganya.
"""
from collections.abc import Sequence

from alembic import op

revision: str = 'k1f3h5j7e90a'
down_revision: str | Sequence[str] | None = 'j0e2g4i6d89f'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMEOUTS = ("SET LOCAL lock_timeout = '1s'", "SET LOCAL statement_timeout = '60s'")

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS ingredient_card_changes (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    outlet_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    ingredient_id TEXT,
    ingredient_name TEXT NOT NULL,
    kind TEXT NOT NULL,
    action TEXT NOT NULL CONSTRAINT check_ingredient_card_changes_action CHECK (action IN ('update', 'delete')),
    fields TEXT[] NOT NULL,
    before JSONB NOT NULL,
    after JSONB,
    user_id TEXT,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
)
"""

INDEXES = (
    'CREATE INDEX IF NOT EXISTS ix_ingredient_card_changes_card ON ingredient_card_changes (card_id, changed_at DESC)',
    'CREATE INDEX IF NOT EXISTS ix_ingredient_card_changes_outlet_ingredient ON ingredient_card_changes (outlet_id, ingredient_id, changed_at DESC)',
)

# Isian yang bisa diubah orang; saldo, waktu, dan penanda sistem tidak dicatat.
FUNCTION = """
CREATE OR REPLACE FUNCTION ingredient_card_change() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    old_values JSONB;
    new_values JSONB;
    changed TEXT[];
BEGIN
    IF OLD.order_id IS NOT NULL OR OLD.count_id IS NOT NULL THEN
        RETURN NULL;
    END IF;
    old_values := jsonb_build_object(
        'qty', OLD.qty, 'unit_price', OLD.unit_price, 'supplier_name', OLD.supplier_name, 'purchase_date', OLD.purchase_date,
        'note', OLD.note, 'cause', OLD.cause, 'ingredient_id', OLD.ingredient_id, 'proof_path', OLD.proof_path,
        'opened_qty', OLD.opened_qty, 'remaining_qty', OLD.remaining_qty, 'business_day', OLD.business_day);
    IF TG_OP = 'DELETE' THEN
        INSERT INTO ingredient_card_changes (outlet_id, card_id, ingredient_id, ingredient_name, kind, action, fields, before, after, user_id)
        VALUES (OLD.outlet_id, OLD.id, OLD.ingredient_id, OLD.ingredient_name, OLD.kind, 'delete', ARRAY[]::TEXT[], old_values, NULL,
                NULLIF(current_setting('app.user_id', true), ''));
        RETURN NULL;
    END IF;
    new_values := jsonb_build_object(
        'qty', NEW.qty, 'unit_price', NEW.unit_price, 'supplier_name', NEW.supplier_name, 'purchase_date', NEW.purchase_date,
        'note', NEW.note, 'cause', NEW.cause, 'ingredient_id', NEW.ingredient_id, 'proof_path', NEW.proof_path,
        'opened_qty', NEW.opened_qty, 'remaining_qty', NEW.remaining_qty, 'business_day', NEW.business_day);
    SELECT COALESCE(array_agg(key ORDER BY key), ARRAY[]::TEXT[]) INTO changed
    FROM jsonb_each(old_values) AS o(key, value)
    WHERE o.value IS DISTINCT FROM new_values -> o.key;
    IF cardinality(changed) = 0 THEN
        RETURN NULL;
    END IF;
    INSERT INTO ingredient_card_changes (outlet_id, card_id, ingredient_id, ingredient_name, kind, action, fields, before, after, user_id)
    VALUES (NEW.outlet_id, NEW.id, NEW.ingredient_id, NEW.ingredient_name, NEW.kind, 'update', changed, old_values, new_values,
            NULLIF(current_setting('app.user_id', true), ''));
    RETURN NULL;
END;
$$
"""

TRIGGER = 'CREATE TRIGGER ingredient_card_change AFTER UPDATE OR DELETE ON ingredient_cards FOR EACH ROW EXECUTE FUNCTION ingredient_card_change()'


def upgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    op.execute(CREATE_TABLE)
    for statement in INDEXES:
        op.execute(statement)
    op.execute(FUNCTION)
    op.execute('DROP TRIGGER IF EXISTS ingredient_card_change ON ingredient_cards')
    op.execute(TRIGGER)


def downgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    op.execute('DROP TRIGGER IF EXISTS ingredient_card_change ON ingredient_cards')
    op.execute('DROP FUNCTION IF EXISTS ingredient_card_change()')
    op.execute('DROP TABLE IF EXISTS ingredient_card_changes')
