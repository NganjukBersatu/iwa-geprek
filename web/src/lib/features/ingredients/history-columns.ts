import type { IngredientMovement } from '$lib/api/types';
import type { Column } from '$lib/components/table/types';
import { EMPTY_VALUE, formatNumber } from '$lib/format/currency';
import { formatDateTime } from '$lib/format/datetime';
import { ingredientText } from '$lib/text/ingredients';
import { termText } from '$lib/text/terms';
import { format } from '$lib/text/format';

const OPENING_CAUSES: ReadonlySet<string> = new Set(['stok_awal', 'stok_awal_bahan']);
const RECOUNT_CAUSE = 'ubah_stok';
const RECORD_FIX_CAUSE = 'koreksi_catat';

// Penjualan dan opname memakai jenis kartu yang sama dengan catatan manual, jadi dibedakan dari rujukannya.
function kindLabel(row: IngredientMovement): string {
	if (row.order_id) return ingredientText.historySale;
	if (row.count_id) return ingredientText.historyCount;
	if (row.cause && OPENING_CAUSES.has(row.cause)) return ingredientText.historyOpening;
	if (row.cause === RECOUNT_CAUSE) return ingredientText.historyRecount;
	if (row.cause === RECORD_FIX_CAUSE) return ingredientText.historyRecordFix;
	return ingredientText.historyKinds[row.kind as keyof typeof ingredientText.historyKinds] ?? row.kind;
}

/** Baris kedua kartu di HP: waktu, pencatat, lalu catatan bila ada. */
export const historySummary = (row: IngredientMovement): string => [formatDateTime(row.created_at), row.user_name, row.note ?? row.cause_label].filter(Boolean).join(' · ');

export const historyColumns: Column<IngredientMovement>[] = [
	{ key: 'jenis', label: ingredientText.historyKind, align: 'left', value: kindLabel },
	{ key: 'waktu', label: termText.recordedAt, align: 'left', value: (row) => formatDateTime(row.created_at) },
	{ key: 'catatan', label: termText.note, align: 'left', value: (row) => row.note ?? row.cause_label ?? EMPTY_VALUE },
	{ key: 'pencatat', label: termText.recordedBy, align: 'left', value: (row) => row.user_name ?? EMPTY_VALUE },
	{ key: 'harga', label: ingredientText.historyUnitPrice, value: (row) => (row.kind === 'masuk' && row.unit_price != null ? format(ingredientText.historyUnitPriceValue, { price: formatNumber(row.unit_price), unit: row.unit }) : EMPTY_VALUE) },
	{ key: 'jumlah', label: termText.quantity, value: (row) => `${Number(row.qty) > 0 ? '+' : ''}${formatNumber(row.qty)} ${row.unit}`, class: (row) => `font-semibold ${Number(row.qty) < 0 ? 'text-danger-700' : 'text-success-700'}` }
];
