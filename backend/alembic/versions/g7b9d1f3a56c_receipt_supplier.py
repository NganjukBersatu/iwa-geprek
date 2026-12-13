"""supplier dan tanggal beli pada barang masuk, pemakaian harian bahan tidak langsung, dan cek non-tunai per metode, rincian uang pecahan saat tutup, penghapusan stok barang jual-ulang

Revision ID: g7b9d1f3a56c
Revises: f6a8c0e2d45b
Create Date: 2026-12-13 10:00:00.000000

Menambah kolom kosong atau bernilai bawaan konstan pada kartu stok bahan, jadi tabel tidak ditulis ulang.
Indeksnya melayani daftar pilihan nama supplier per cabang dan satu isian harian per bahan, dibuat tanpa mengunci tabel.
Stok Barang Jual-Ulang dihapus (keputusan user, 14 Desember 2026): menu yang modalnya dari kartu stok diberi harga pokok tetap dari modal terakhirnya,
izin stok.atur dicabut dari semua peran, lalu tabel stock_cards dan stock_items beserta trigger dan fungsinya dihapus.
Down tidak mengembalikan kedua tabel itu karena datanya sudah tidak ada; Down hanya membatalkan bagian lain migrasi ini.
"""
from collections.abc import Sequence

from alembic import op

revision: str = 'g7b9d1f3a56c'
down_revision: str | Sequence[str] | None = 'f6a8c0e2d45b'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMEOUTS = ("SET LOCAL lock_timeout = '1s'", "SET LOCAL statement_timeout = '180s'")
TABLE = 'ingredient_cards'
CONSTRAINT = 'check_ingredient_cards_supplier_name_length'
INDEX = 'index_ingredient_cards_on_outlet_id_and_supplier_name'
DAILY_INDEX = 'unique_ingredient_cards_ingredient_id_usage_date'
ACTUALS = 'cash_session_method_actuals'

# Dibuat NOT VALID lalu divalidasi terpisah, dan dilewati bila sudah ada supaya migrasi bisa diulang.
ADD_CHECK = f"""
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE connamespace = current_schema()::regnamespace AND conname = '{CONSTRAINT}') THEN
        ALTER TABLE {TABLE} ADD CONSTRAINT {CONSTRAINT} CHECK (char_length(supplier_name) <= 100) NOT VALID;
    END IF;
END $$;
"""


# Seperti uang laci: yang dicatat hanya perubahan sesudah sesi ditutup, jadi isian saat tutup tidak masuk jejak.
ACTUALS_AUDIT = f"""
CREATE OR REPLACE FUNCTION {ACTUALS}_money_change() RETURNS trigger AS $$
DECLARE
    changed {ACTUALS}%ROWTYPE;
    session cash_sessions%ROWTYPE;
    amount_before NUMERIC := 0;
    amount_after NUMERIC := 0;
BEGIN
    IF TG_OP = 'DELETE' THEN
        changed := OLD;
    ELSE
        changed := NEW;
        amount_after := NEW.amount;
    END IF;
    IF TG_OP <> 'INSERT' THEN
        amount_before := OLD.amount;
    END IF;
    IF TG_OP = 'UPDATE' AND amount_before = amount_after THEN
        RETURN NULL;
    END IF;
    SELECT * INTO session FROM cash_sessions WHERE id = changed.cash_session_id;
    IF session.status IS DISTINCT FROM 'CLOSED' THEN
        RETURN NULL;
    END IF;
    PERFORM money_change_write(session.outlet_id, session.business_day, 'session', session.id, session.id,
        concat_ws(' · ', NULLIF(session.shift_code, ''), changed.label), CASE WHEN TG_OP = 'DELETE' THEN 'delete' ELSE 'update' END,
        amount_before, amount_after, ARRAY['noncash_actual']);
    RETURN NULL;
END $$ LANGUAGE plpgsql
"""


COUNT_CHECK = """
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'check_cash_sessions_cash_count_array') THEN
        ALTER TABLE cash_sessions ADD CONSTRAINT check_cash_sessions_cash_count_array CHECK (jsonb_typeof(cash_count) = 'array') NOT VALID;
    END IF;
END $$
"""

# Menu jual-ulang tanpa resep dan tanpa harga pokok tetap tetap bisa dijual: modal terakhirnya dipakai sebagai harga pokok tetap.
CARRY_RESALE_COST = """
DO $$
BEGIN
    IF to_regclass('stock_cards') IS NULL OR to_regclass('stock_items') IS NULL THEN
        RETURN;
    END IF;
    UPDATE menu_items AS menu
    SET fixed_cost = latest.cost
    FROM (
        SELECT DISTINCT ON (card.menu_item_id) card.menu_item_id, card.cost_after AS cost
        FROM stock_cards AS card
        WHERE card.cost_after IS NOT NULL AND card.menu_item_id IS NOT NULL
        ORDER BY card.menu_item_id, card.created_at DESC, card.id DESC
    ) AS latest
    WHERE menu.id = latest.menu_item_id
      AND menu.fixed_cost IS NULL
      AND latest.cost >= 0 AND latest.cost < 100000000
      AND EXISTS (SELECT 1 FROM stock_items AS item WHERE item.menu_item_id = menu.id AND item.is_tracked)
      AND NOT EXISTS (SELECT 1 FROM recipe_ingredients AS recipe WHERE recipe.menu_item_id = menu.id);
END $$
"""
REVOKE_MANAGE_STOCK = """
UPDATE roles
SET permissions = (SELECT coalesce(json_agg(code), '[]'::json) FROM json_array_elements(permissions) AS code WHERE code::text <> '"stok.atur"')
WHERE permissions::text LIKE '%"stok.atur"%'
"""
# Fungsi ini menyentuh stock_cards, jadi diganti dulu sebelum tabelnya dihapus.
ORDER_DAY_CASCADE = """
CREATE OR REPLACE FUNCTION orders_business_day_cascade() RETURNS trigger AS $$
BEGIN
    UPDATE overpayments SET business_day = NULL WHERE order_id = NEW.id;
    UPDATE ingredient_cards SET business_day = NULL WHERE order_id = NEW.id;
    RETURN NULL;
END $$ LANGUAGE plpgsql
"""
DROP_RESALE = (
    'DROP TABLE IF EXISTS stock_cards',
    'DROP TABLE IF EXISTS stock_items',
    'DROP FUNCTION IF EXISTS stock_card_balance()',
    'DROP FUNCTION IF EXISTS stock_item_opening_balance()',
    'DROP FUNCTION IF EXISTS stock_cards_business_day()',
)


def upgrade() -> None:
    for statement in TIMEOUTS:
        op.execute(statement)
    op.execute(f'ALTER TABLE {TABLE} ADD COLUMN IF NOT EXISTS supplier_name TEXT, ADD COLUMN IF NOT EXISTS purchase_date DATE, '
               'ADD COLUMN IF NOT EXISTS price_averaged BOOLEAN NOT NULL DEFAULT false, '
               'ADD COLUMN IF NOT EXISTS usage_date DATE, ADD COLUMN IF NOT EXISTS opened_qty NUMERIC(16,3), ADD COLUMN IF NOT EXISTS remaining_qty NUMERIC(16,3)')
    op.execute(ADD_CHECK)
    op.execute(
        f'CREATE TABLE IF NOT EXISTS {ACTUALS} ('
        'cash_session_id VARCHAR NOT NULL, '
        f'label TEXT NOT NULL CONSTRAINT check_{ACTUALS}_label_length CHECK (char_length(label) BETWEEN 1 AND 100), '
        f'amount NUMERIC(12,2) NOT NULL CONSTRAINT check_{ACTUALS}_amount_not_negative CHECK (amount >= 0), '
        f'CONSTRAINT pk_{ACTUALS} PRIMARY KEY (cash_session_id, label), '
        'CONSTRAINT fk_cash_session_method_actuals_cash_session_id_cash_sessions FOREIGN KEY (cash_session_id) REFERENCES cash_sessions (id) ON DELETE RESTRICT)'
    )
    op.execute('ALTER TABLE cash_sessions ADD COLUMN IF NOT EXISTS cash_count JSONB')
    op.execute(COUNT_CHECK)
    op.execute('ALTER TABLE cash_sessions VALIDATE CONSTRAINT check_cash_sessions_cash_count_array')
    op.execute(ACTUALS_AUDIT)
    op.execute(f'DROP TRIGGER IF EXISTS {ACTUALS}_money_change ON {ACTUALS}')
    op.execute(f'CREATE TRIGGER {ACTUALS}_money_change AFTER INSERT OR UPDATE OR DELETE ON {ACTUALS} FOR EACH ROW EXECUTE FUNCTION {ACTUALS}_money_change()')
    op.execute(f'ALTER TABLE {TABLE} VALIDATE CONSTRAINT {CONSTRAINT}')
    op.execute(CARRY_RESALE_COST)
    op.execute(REVOKE_MANAGE_STOCK)
    op.execute(ORDER_DAY_CASCADE)
    for statement in DROP_RESALE:
        op.execute(statement)
    with op.get_context().autocommit_block():
        # Sisa pembuatan serentak yang gagal tidak valid, jadi dibuang dulu.
        op.execute(f'DROP INDEX CONCURRENTLY IF EXISTS {INDEX}')
        op.execute(f'CREATE INDEX CONCURRENTLY {INDEX} ON {TABLE} (outlet_id, supplier_name) WHERE supplier_name IS NOT NULL')
        op.execute(f'DROP INDEX CONCURRENTLY IF EXISTS {DAILY_INDEX}')
        op.execute(f'CREATE UNIQUE INDEX CONCURRENTLY {DAILY_INDEX} ON {TABLE} (ingredient_id, usage_date) WHERE usage_date IS NOT NULL')


def downgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(f'DROP INDEX CONCURRENTLY IF EXISTS {INDEX}')
        op.execute(f'DROP INDEX CONCURRENTLY IF EXISTS {DAILY_INDEX}')
    for statement in TIMEOUTS:
        op.execute(statement)
    op.execute(f'DROP TABLE IF EXISTS {ACTUALS}')
    op.execute(f'DROP FUNCTION IF EXISTS {ACTUALS}_money_change()')
    op.execute('ALTER TABLE cash_sessions DROP COLUMN IF EXISTS cash_count')
    op.execute(f'ALTER TABLE {TABLE} DROP COLUMN IF EXISTS supplier_name, DROP COLUMN IF EXISTS purchase_date, DROP COLUMN IF EXISTS price_averaged, '
               'DROP COLUMN IF EXISTS usage_date, DROP COLUMN IF EXISTS opened_qty, DROP COLUMN IF EXISTS remaining_qty')
