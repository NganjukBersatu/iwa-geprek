import type { ManualDiscountReport, PromoUsage } from '$lib/api/types';
import type { Column } from '$lib/components/table/types';
import { EMPTY_VALUE, formatNumber, formatRupiah } from '$lib/format/currency';
import { termText } from '$lib/text/terms';
import { channelDiscountReportText } from '$lib/text/channel-discount-report';
import { promoReportText } from '$lib/text/promo-report';

export const promoUsageColumns: Column<PromoUsage>[] = [
	{ key: 'nama', label: termText.promo, value: (row) => row.name, sort: 'name' },
	{ key: 'transaksi', label: termText.transaction, value: (row) => formatNumber(row.transactions, 0), sort: 'transactions' },
	{ key: 'gratis', label: promoReportText.freeTransactions, value: (row) => (row.free_transactions > 0 ? formatNumber(row.free_transactions, 0) : EMPTY_VALUE), sort: 'free' },
	{ key: 'potongan', label: promoReportText.totalDiscount, value: (row) => formatRupiah(row.total_discount), class: () => 'font-semibold', sort: 'discount' },
	{ key: 'rata', label: promoReportText.averagePerTransaction, value: (row) => formatRupiah(row.average_discount), sort: 'average' },
	{ key: 'bersih', label: promoReportText.netRevenue, value: (row) => formatRupiah(row.net_revenue), sort: 'net_revenue' }
];

export const manualDiscountColumns: Column<ManualDiscountReport['rows'][number]>[] = [
	{ key: 'tujuan', label: channelDiscountReportText.purpose, value: (row) => row.purpose },
	{ key: 'transaksi', label: termText.transaction, value: (row) => formatNumber(row.transactions, 0) },
	{ key: 'potongan', label: channelDiscountReportText.discount, value: (row) => formatRupiah(row.discount), class: () => 'font-semibold' },
	{ key: 'hpp', label: channelDiscountReportText.discountCost, value: (row) => formatRupiah(row.cost) }
];
