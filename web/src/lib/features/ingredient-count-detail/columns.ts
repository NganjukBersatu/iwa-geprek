import type { StockRow } from '$lib/api/types';
import type { Column } from '$lib/components/table/types';
import { EMPTY_VALUE, formatNumber } from '$lib/format/currency';
import { format } from '$lib/text/format';
import { termText } from '$lib/text/terms';
import { ingredientCountText } from '$lib/text/ingredient-counts';
import { ingredientCountDetailText } from '$lib/text/ingredient-count-detail';
import { movementColumns, withUnit } from '../ingredient-counts/columns';

export type LineStatus = 'uncounted' | 'match' | 'used' | 'spike' | 'difference' | 'check';

export const STATUS_LABELS: Record<LineStatus, string> = {
	uncounted: ingredientCountDetailText.notCounted,
	match: ingredientCountDetailText.match,
	used: termText.usedStock,
	spike: ingredientCountDetailText.usageSpike,
	difference: termText.difference,
	check: ingredientCountText.systemMinus
};

export const STATUS_TONES = { uncounted: 'neutral', match: 'success', used: 'info', spike: 'warning', difference: 'warning', check: 'danger' } as const;

/** Satu bahan opname: tidak dihitung, cocok, berselisih, atau stok sistemnya minus sehingga selisihnya tidak bisa dinilai. */
export function lineStatus(row: StockRow): LineStatus {
	if (row.counted === null) return 'uncounted';
	if (row.replacement_status === 'check') return 'check';
	if (row.replacement_status === 'used') return row.usage_spike ? 'spike' : 'used';
	return Number(row.difference ?? 0) === 0 ? 'match' : 'difference';
}

export const signed = (value: string | null): string => {
	if (value === null) return EMPTY_VALUE;
	const number = Number(value);
	return `${number > 0 ? '+' : ''}${formatNumber(number)}`;
};

/** Pemakaian per hari bahan tidak langsung beserta rata-rata biasanya; strip untuk bahan lain. */
export function usagePerDay(row: StockRow): string {
	if (row.usage_per_day === null || row.usage_per_day === undefined) return EMPTY_VALUE;
	const now = format(ingredientCountDetailText.perDayValue, { quantity: formatNumber(Number(row.usage_per_day)), unit: row.unit });
	if (row.usual_per_day === null || row.usual_per_day === undefined) return now;
	return format(ingredientCountDetailText.perDayWithUsual, { now, usual: formatNumber(Number(row.usual_per_day)) });
}

/** Rincian opname tersimpan: pergerakan sejak opname sebelumnya, lalu jumlah fisik, selisih, dan status. */
export const detailColumns: Column<StockRow>[] = [
	...movementColumns.map(({ sort: _sort, ...column }) => column),
	{ key: 'real', label: termText.physicalCount, value: (row) => (row.counted === null ? EMPTY_VALUE : withUnit(row.counted, row.unit)) },
	{ key: 'selisih', label: termText.difference, value: (row) => (row.difference === null ? EMPTY_VALUE : `${signed(row.difference)} ${row.unit}`.trim()) },
	{
		key: 'perHari',
		label: ingredientCountDetailText.usagePerDay,
		value: usagePerDay
	},
	{ key: 'status', label: termText.status, align: 'left', value: (row) => STATUS_LABELS[lineStatus(row)] }
];
