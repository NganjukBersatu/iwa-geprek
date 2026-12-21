import type { IngredientMovement } from '$lib/api/types';
import type { Column } from '$lib/components/table/types';
import { formatDate } from '$lib/date/range';
import { EMPTY_VALUE, formatNumber, formatRupiah } from '$lib/format/currency';
import { formatDateTime } from '$lib/format/datetime';
import { USE, WASTE } from './kinds';
import { termText } from '$lib/text/terms';
import { ingredientLossText } from '$lib/text/ingredient-losses';

/** Nilai rupiah; yang dinilai dengan harga sekarang ditandai perkiraan. */
export function movementValue(row: IngredientMovement): string {
	if (row.total_price == null) return EMPTY_VALUE;
	return row.price_estimated ? `≈ ${formatRupiah(row.total_price)}` : formatRupiah(row.total_price);
}

/** Kolom riwayat bahan yang sama di rincian satu catatan: tanpa kolom bahan, jumlah merah karena stok keluar. */
export const relatedLossColumns = (kind: string): Column<IngredientMovement>[] =>
	lossColumns(kind)
		.filter((column) => column.key !== 'bahan')
		.map((column) => ({ ...column, sort: undefined, ...(column.key === 'jumlah' ? { class: () => 'font-semibold text-danger-700' } : {}) }));

export const lossColumns = (kind: string): Column<IngredientMovement>[] => [
	{ key: 'bahan', label: termText.ingredient, align: 'left', value: (row) => row.ingredient_name, sort: 'ingredient' },
	{ key: 'hari', label: termText.day, align: 'left', value: (row) => formatDate(row.business_day), sort: 'business_day' },
	{ key: 'waktu', label: termText.recordedAt, align: 'left', value: (row) => formatDateTime(row.created_at), sort: 'created_at' },
	...(kind === USE
		? [
				{ key: 'dibuka', label: ingredientLossText.openedToday, value: (row: IngredientMovement) => (row.opened_qty == null ? EMPTY_VALUE : `${formatNumber(Number(row.opened_qty))} ${row.unit}`) },
				{ key: 'sisa', label: ingredientLossText.leftToday, value: (row: IngredientMovement) => (row.remaining_qty == null ? EMPTY_VALUE : `${formatNumber(Number(row.remaining_qty))} ${row.unit}`) }
			]
		: []),
	{ key: 'jumlah', label: kind === USE ? ingredientLossText.usedColumn : termText.quantity, value: (row) => `${formatNumber(Math.abs(Number(row.qty)))} ${row.unit}`, sort: 'qty' },
	{ key: 'nilai', label: ingredientLossText.value, value: (row) => movementValue(row) },
	...(kind === WASTE ? [{ key: 'sebab', label: ingredientLossText.cause, align: 'left' as const, value: (row: IngredientMovement) => row.cause_label ?? EMPTY_VALUE, sort: 'cause' }] : []),
	{ key: 'pencatat', label: termText.recordedBy, align: 'left', value: (row) => row.user_name ?? EMPTY_VALUE, sort: 'user' }
];
