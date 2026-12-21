import type { IngredientMovement } from '$lib/api/types';
import type { Column } from '$lib/components/table/types';
import { formatDate } from '$lib/date/range';
import { EMPTY_VALUE, formatNumber, formatRupiah } from '$lib/format/currency';
import { formatDateTime } from '$lib/format/datetime';
import { ingredientReceiptText } from '$lib/text/ingredient-receipts';
import { termText } from '$lib/text/terms';
import { format } from '$lib/text/format';

/** Kolom riwayat harga satu bahan di rincian barang masuk. */
export const priceHistoryColumns: Column<IngredientMovement>[] = [
	{ key: 'tanggal-beli', label: ingredientReceiptText.purchaseDate, align: 'left', value: (row) => formatDate(row.purchase_date ?? row.business_day) },
	{ key: 'supplier', label: ingredientReceiptText.supplier, align: 'left', value: (row) => row.supplier_name ?? EMPTY_VALUE },
	{ key: 'jumlah', label: ingredientReceiptText.stockIn, value: (row) => `${formatNumber(row.qty)} ${row.unit}`, class: () => 'font-semibold text-success-700' },
	{ key: 'harga-satuan', label: ingredientReceiptText.unitPrice, value: (row) => (row.unit_price == null ? EMPTY_VALUE : format(ingredientReceiptText.unitPriceValue, { price: formatNumber(row.unit_price) })) },
	{ key: 'harga-total', label: ingredientReceiptText.totalPrice, value: (row) => (row.total_price == null ? EMPTY_VALUE : formatRupiah(Number(row.total_price))) }
];

export const receiptColumns: Column<IngredientMovement>[] = [
	{ key: 'bahan', label: termText.ingredient, align: 'left', value: (row) => row.ingredient_name, sort: 'ingredient' },
	{ key: 'supplier', label: ingredientReceiptText.supplier, align: 'left', value: (row) => row.supplier_name ?? EMPTY_VALUE },
	{ key: 'tanggal-beli', label: ingredientReceiptText.purchaseDate, align: 'left', value: (row) => (row.purchase_date ? formatDate(row.purchase_date) : EMPTY_VALUE) },
	{ key: 'harga-total', label: ingredientReceiptText.totalPrice, value: (row) => (row.total_price == null ? EMPTY_VALUE : formatRupiah(Number(row.total_price))) },
	{ key: 'hari', label: termText.day, align: 'left', value: (row) => formatDate(row.business_day), sort: 'business_day' },
	{ key: 'waktu', label: termText.recordedAt, align: 'left', value: (row) => formatDateTime(row.created_at), sort: 'created_at' },
	{ key: 'pencatat', label: termText.recordedBy, align: 'left', value: (row) => row.user_name ?? EMPTY_VALUE, sort: 'user' },
	{ key: 'jumlah', label: ingredientReceiptText.stockIn, value: (row) => `${formatNumber(row.qty)} ${row.unit}`, class: () => 'font-semibold', sort: 'qty' }
];
