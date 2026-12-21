import type { IngredientCount, StockRow } from '$lib/api/types';
import type { Column } from '$lib/components/table/types';
import { EMPTY_VALUE, formatNumber, formatNumberOrDash } from '$lib/format/currency';
import { formatDateTime } from '$lib/format/datetime';
import { termText } from '$lib/text/terms';
import { ingredientCountText } from '$lib/text/ingredient-counts';

/** Angka beserta satuannya dalam satu sel, misalnya "20.000 gram". */
export const withUnit = (value: number | string, unit: string): string => `${formatNumber(value)} ${unit}`.trim();

/** Stok (stok awal ditambah barang masuk) dan pergerakannya sejak opname sebelumnya; dipakai lembar opname dan halaman rincian opname supaya tampilannya sama. */
export const movementColumns: Column<StockRow>[] = [
	{ key: 'bahan', label: termText.ingredient, align: 'left', value: (row) => row.name, sort: 'name' },
	{ key: 'stok', label: termText.stock, value: (row) => withUnit(Number(row.opening_stock) + Number(row.purchased), row.unit), sort: 'stock' },
	{ key: 'pengeluaran', label: termText.usedStock, value: (row) => formatNumberOrDash(row.used), sort: 'used' },
	{ key: 'rusak', label: termText.damaged, value: (row) => formatNumberOrDash(row.wasted), sort: 'wasted' },
	{ key: 'rnd', label: 'RnD', value: (row) => formatNumberOrDash(row.rnd), sort: 'rnd' },
	{ key: 'penyesuaian', label: ingredientCountText.adjustment, value: (row) => (Number(row.adjustment) === 0 ? formatNumber(0) : withUnit(row.adjustment, row.unit)), sort: 'adjustment' },
	{ key: 'akhir', label: ingredientCountText.closingStock, value: (row) => withUnit(row.closing_stock, row.unit), class: () => 'font-semibold', sort: 'closing' }
];

const countedColumn: Column<StockRow> = { key: 'real', label: termText.physicalCount, value: () => '' };
const resultColumns: Column<StockRow>[] = [
	{ key: 'selisih', label: termText.difference, value: () => '' },
	{ key: 'status', label: termText.status, align: 'left', value: () => '' }
];

/** Selisih dan status dihitung dari ketikan di layar, jadi tidak bisa diurutkan; kolom jumlah fisik hanya saat mengubah. */
export const sheetColumns: Column<StockRow>[] = [...movementColumns, ...resultColumns];
export const editingColumns: Column<StockRow>[] = [...movementColumns, countedColumn, ...resultColumns];

export const SOURCE_LABELS: Record<string, string> = { web: ingredientCountText.sourceWeb, tablet: ingredientCountText.sourceTablet };

/** Satu baris riwayat adalah satu opname yang sudah disimpan. */
export const historyColumns: Column<IngredientCount>[] = [
	{ key: 'waktu', label: ingredientCountText.countedAt, align: 'left', value: (row) => formatDateTime(row.created_at), sort: 'closed_at' },
	{ key: 'petugas', label: ingredientCountText.user, align: 'left', value: (row) => row.user_name ?? EMPTY_VALUE, sort: 'user' },
	{ key: 'sumber', label: ingredientCountText.source, align: 'left', value: (row) => SOURCE_LABELS[row.source] ?? row.source },
	{ key: 'bahan', label: ingredientCountText.countedIngredients, value: (row) => formatNumber(row.ingredient_count, 0), sort: 'ingredients' },
	{ key: 'catatan', label: termText.note, align: 'left', value: (row) => row.note ?? EMPTY_VALUE }
];
