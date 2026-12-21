import type { IngredientCardChange } from '$lib/api/types';
import type { Column } from '$lib/components/table/types';
import { formatDate } from '$lib/date/range';
import { EMPTY_VALUE, formatNumber, formatRupiah } from '$lib/format/currency';
import { formatDateTime } from '$lib/format/datetime';
import { format } from '$lib/text/format';
import { ingredientText } from '$lib/text/ingredients';

type FieldName = keyof typeof ingredientText.changeFields;

const QUANTITIES: ReadonlySet<string> = new Set(['qty', 'opened_qty', 'remaining_qty']);
const DATES: ReadonlySet<string> = new Set(['purchase_date', 'business_day']);
// Kode sebab, id bahan, dan jalur foto tidak bermakna bagi pembaca, jadi cukup disebut diganti.
const REPLACED_ONLY: ReadonlySet<string> = new Set(['cause', 'ingredient_id', 'proof_path']);

const fieldLabel = (field: string): string => ingredientText.changeFields[field as FieldName] ?? field;

/** Nilai satu isian dalam bentuk yang dibaca orang; jumlah ditulis tanpa tanda karena arahnya sudah dari jenis catatan. */
export function changeValue(field: string, value: string | null | undefined, unit: string | null): string {
	if (value === null || value === undefined || value === '') return EMPTY_VALUE;
	if (QUANTITIES.has(field)) return `${formatNumber(Math.abs(Number(value)))} ${unit ?? ''}`.trim();
	if (field === 'unit_price') return formatRupiah(Number(value));
	if (DATES.has(field)) return formatDate(value);
	return value;
}

/** Satu kalimat per isian yang berubah. */
export function changeLines(change: IngredientCardChange): string[] {
	return change.fields.map((field) =>
		REPLACED_ONLY.has(field)
			? format(ingredientText.changeReplaced, { field: fieldLabel(field) })
			: format(ingredientText.changeLine, { field: fieldLabel(field), before: changeValue(field, change.before[field], change.unit), after: changeValue(field, change.after?.[field], change.unit) })
	);
}

export const changeColumns: Column<IngredientCardChange>[] = [
	{ key: 'waktu', label: ingredientText.changedAt, align: 'left', value: (row) => formatDateTime(row.changed_at) },
	{ key: 'oleh', label: ingredientText.changedBy, align: 'left', value: (row) => row.user_name ?? ingredientText.unknownPerson },
	{ key: 'perubahan', label: ingredientText.changeColumn, align: 'left', value: (row) => changeLines(row).join('; ') }
];

export const deletedColumns: Column<IngredientCardChange>[] = [
	{ key: 'waktu', label: ingredientText.deletedAt, align: 'left', value: (row) => formatDateTime(row.changed_at) },
	{ key: 'oleh', label: ingredientText.deletedBy, align: 'left', value: (row) => row.user_name ?? ingredientText.unknownPerson },
	{ key: 'jenis', label: ingredientText.historyKind, align: 'left', value: (row) => ingredientText.historyKinds[row.kind as keyof typeof ingredientText.historyKinds] ?? row.kind },
	{ key: 'hari', label: ingredientText.changeFields.business_day, align: 'left', value: (row) => changeValue('business_day', row.before['business_day'], row.unit) },
	{ key: 'catatan', label: ingredientText.changeFields.note, align: 'left', value: (row) => row.before['note'] ?? EMPTY_VALUE },
	{ key: 'jumlah', label: ingredientText.changeFields.qty, value: (row) => changeValue('qty', row.before['qty'], row.unit), class: () => 'font-semibold' }
];
