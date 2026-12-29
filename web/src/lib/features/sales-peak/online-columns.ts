import type { OnlineSourceReport } from '$lib/api/types';
import type { Column } from '$lib/components/table/types';
import { formatNumber, formatRupiah } from '$lib/format/currency';
import { channelDiscountReportText as text } from '$lib/text/channel-discount-report';
import { termText } from '$lib/text/terms';

export const onlineSourceColumns: Column<OnlineSourceReport['rows'][number]>[] = [
	{ key: 'sumber', label: text.source, value: (row) => row.source },
	{ key: 'penjualan', label: text.sales, value: (row) => formatNumber(row.sales, 0) },
	{ key: 'nilai', label: text.menuValue, value: (row) => formatRupiah(row.menu_value) },
	{ key: 'diterima', label: text.received, value: (row) => formatRupiah(row.received), class: () => 'font-semibold' },
	{ key: 'hpp', label: text.cost, value: (row) => formatRupiah(row.cost) },
	{ key: 'laba', label: termText.menuMargin, value: (row) => formatRupiah(row.gross_profit) }
];
