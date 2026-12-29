import type { SupplierTotal } from '$lib/api/types';
import type { Column } from '$lib/components/table/types';
import { formatDate } from '$lib/date/range';
import { formatNumber, formatRupiah } from '$lib/format/currency';
import { supplierText } from '$lib/text/suppliers';

/** Nama supplier menjadi kunci baris karena supplier belum punya catatan sendiri. */
export type SupplierRow = SupplierTotal & { id: string };

export const supplierColumns: Column<SupplierRow>[] = [
	{ key: 'supplier', label: supplierText.name, align: 'left', value: (row) => row.supplier_name },
	{ key: 'catatan', label: supplierText.receiptCount, value: (row) => formatNumber(row.receipt_count, 0) },
	{ key: 'terakhir', label: supplierText.lastReceipt, align: 'left', value: (row) => formatDate(row.last_business_day) },
	{ key: 'belanja', label: supplierText.spent, value: (row) => formatRupiah(Number(row.total)), class: () => 'font-semibold' }
];
