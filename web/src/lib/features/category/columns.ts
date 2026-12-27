import type { CategorySales, DailyMenuSales, MenuSales, MenuSalesFigures, UnsoldMenu } from '$lib/api/types';
import type { Column } from '$lib/components/table/types';
import { EMPTY_VALUE, formatNumber, formatPercentPlain, formatRupiah } from '$lib/format/currency';
import { formatDay } from '$lib/format/datetime';
import { formatDate } from '$lib/date/range';
import { format } from '$lib/text/format';
import { termText } from '$lib/text/terms';
import { categoryReportText } from '$lib/text/category-report';
import { menuGroupLabel } from '../menu-categories/labels';

/** Perubahan omzet terhadap periode sebelumnya; "Baru" bila periode sebelumnya belum ada penjualan di kategori itu. */
export function changeText(row: CategorySales): string {
	if (row.revenue_change_percent !== null) {
		return `${Number(row.revenue_change_percent) > 0 ? '+' : ''}${formatPercentPlain(row.revenue_change_percent)}`;
	}
	return Number(row.previous_revenue) === 0 && Number(row.revenue) > 0 ? categoryReportText.newCategory : EMPTY_VALUE;
}

export const menuColumns: Column<MenuSales>[] = [
	{ key: 'menu', label: categoryReportText.productName, value: (row) => row.name, sort: 'name' },
	{ key: 'qty', label: categoryReportText.quantity, value: (row) => formatNumber(row.qty, 0), sort: 'qty' },
	{ key: 'omzet', label: categoryReportText.total, value: (row) => formatRupiah(row.revenue), class: () => 'font-semibold', sort: 'revenue' }
];

const nowrap = () => 'whitespace-nowrap';
const amountColumn = (key: string, label: string, amount: (row: MenuSales) => string): Column<MenuSales> => ({ key, label, value: (row) => formatRupiah(amount(row)), class: nowrap });
const countColumn = (key: string, label: string, count: (row: MenuSales) => number): Column<MenuSales> => ({ key, label, value: (row) => formatNumber(count(row), 0) });

export const menuBreakdownColumns: Column<MenuSales>[] = [
	{ key: 'menu', label: categoryReportText.productName, value: (row) => row.name, sort: 'name' },
	countColumn('full_qty', categoryReportText.fullQuantity, (row) => row.full_qty),
	amountColumn('full_amount', categoryReportText.fullAmount, (row) => row.full_amount),
	countColumn('discount_qty', categoryReportText.discountQuantity, (row) => row.discount_qty),
	amountColumn('discount_amount', categoryReportText.discountAmount, (row) => row.discount_amount),
	amountColumn('discount_net', categoryReportText.discountNet, (row) => row.discount_net),
	countColumn('free_qty', categoryReportText.freeQuantity, (row) => row.free_qty),
	amountColumn('free_value', categoryReportText.freeValue, (row) => row.free_value),
	{ key: 'omzet', label: categoryReportText.totalPaid, value: (row) => formatRupiah(row.revenue), class: () => 'font-semibold whitespace-nowrap', sort: 'revenue' }
];

/** Baris Total rincian penuh, diskon, dan gratis; uang dijumlah dalam sen supaya tidak ada galat pecahan. */
export function breakdownTotals(menus: MenuSales[]): Record<string, string> {
	const count = (of: (row: MenuSales) => number) => formatNumber(menus.reduce((sum, row) => sum + of(row), 0), 0);
	const amount = (of: (row: MenuSales) => string) => formatRupiah(menus.reduce((sum, row) => sum + Math.round(Number(of(row)) * 100), 0) / 100);
	return {
		full_qty: count((row) => row.full_qty),
		full_amount: amount((row) => row.full_amount),
		discount_qty: count((row) => row.discount_qty),
		discount_amount: amount((row) => row.discount_amount),
		discount_net: amount((row) => row.discount_net),
		free_qty: count((row) => row.free_qty),
		free_value: amount((row) => row.free_value)
	};
}

// Angka unduhan ditulis polos (tanpa Rp dan pemisah ribuan) supaya bisa dijumlahkan di Excel.
const plain = (value: string | number) => Number(value).toFixed(0);
const textColumn = (key: string, label: string, value: (row: DailyExportRow) => string): Column<DailyExportRow> => ({ key, label, align: 'left', value });
const plainColumn = (key: string, label: string, amount: (row: DailyExportRow) => string | number): Column<DailyExportRow> => ({ key, label, value: (row) => plain(amount(row)) });

export const menuExportColumns: Column<DailyExportRow>[] = [
	textColumn('group', categoryReportText.group, (row) => (row.isTotal ? '' : menuGroupLabel(row.menu_group))),
	textColumn('category', categoryReportText.category, (row) => row.category),
	textColumn('menu', categoryReportText.product, (row) => row.name),
	plainColumn('qty', categoryReportText.exportQuantity, (row) => row.qty),
	plainColumn('full_qty', categoryReportText.exportFullQuantity, (row) => row.full_qty),
	plainColumn('full_amount', categoryReportText.fullAmount, (row) => row.full_amount),
	plainColumn('discount_qty', categoryReportText.exportDiscountQuantity, (row) => row.discount_qty),
	plainColumn('discount_gross', categoryReportText.exportDiscountGross, (row) => row.discount_gross),
	plainColumn('discount_amount', categoryReportText.discountAmount, (row) => row.discount_amount),
	plainColumn('discount_net', categoryReportText.discountNet, (row) => row.discount_net),
	plainColumn('free_qty', categoryReportText.exportFreeQuantity, (row) => row.free_qty),
	plainColumn('free_value', categoryReportText.freeValue, (row) => row.free_value),
	plainColumn('revenue', categoryReportText.totalPaid, (row) => row.revenue)
];

export type DailyExportRow = MenuSalesFigures & { day?: string; isTotal?: boolean };

// Angka dari server sudah rupiah bulat dari server, jadi penjumlahannya tidak menimbulkan galat pecahan.
function totalRow(rows: MenuSalesFigures[], day: string, name: string): DailyExportRow {
	const count = (of: (row: MenuSalesFigures) => number) => rows.reduce((sum, row) => sum + of(row), 0);
	const amount = (of: (row: MenuSalesFigures) => string) => String(rows.reduce((sum, row) => sum + Number(of(row)), 0));
	return {
		day,
		name,
		category: '',
		menu_group: null,
		isTotal: true,
		qty: count((row) => row.qty),
		revenue: amount((row) => row.revenue),
		full_qty: count((row) => row.full_qty),
		full_amount: amount((row) => row.full_amount),
		discount_qty: count((row) => row.discount_qty),
		discount_gross: amount((row) => row.discount_gross),
		discount_amount: amount((row) => row.discount_amount),
		discount_net: amount((row) => row.discount_net),
		free_qty: count((row) => row.free_qty),
		free_value: amount((row) => row.free_value)
	};
}

/** Baris produk disusul total keseluruhan. */
export function periodExportRows(rows: MenuSales[]): DailyExportRow[] {
	return rows.length === 0 ? [] : [...rows, totalRow(rows, '', categoryReportText.grandTotal)];
}

/** Baris per hari disusul total harinya, lalu total keseluruhan di akhir; server sudah mengurutkan menurut tanggal. */
export function dailyExportRows(rows: DailyMenuSales[]): DailyExportRow[] {
	if (rows.length === 0) return [];
	const days = new Map<string, DailyMenuSales[]>();
	for (const row of rows) {
		days.set(row.day, [...(days.get(row.day) ?? []), row]);
	}
	return [
		...[...days].flatMap(([day, sold]) => [...sold, totalRow(sold, day, format(categoryReportText.dayTotal, { date: formatDate(day) }))]),
		totalRow(rows, '', categoryReportText.grandTotal)
	];
}

export const dailyExportColumns: Column<DailyExportRow>[] = [
	{ key: 'day', label: categoryReportText.date, align: 'left', value: (row) => (row.day ? formatDate(row.day) : '') },
	...menuExportColumns
];

export const unsoldColumns: Column<UnsoldMenu>[] = [
	{ key: 'name', label: termText.menu, value: (row) => row.name, sort: 'name' },
	{ key: 'category', label: termText.category, align: 'left', value: (row) => row.category ?? termText.noCategory, sort: 'category' },
	{ key: 'price', label: termText.price, value: (row) => formatRupiah(row.price), sort: 'price' },
	{ key: 'created', label: categoryReportText.addedToCatalog, value: (row) => formatDay(row.created_at), sort: 'created' },
	{ key: 'last', label: categoryReportText.lastSold, value: (row) => (row.last_sold_at ? formatDay(row.last_sold_at) : categoryReportText.neverSold), sort: 'last_sold' }
];
