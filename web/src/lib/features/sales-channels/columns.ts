import type { SalesChannel } from '$lib/api/types';
import type { Tone } from '$lib/components/card/tone';
import type { Column } from '$lib/components/table/types';
import { EMPTY_VALUE, formatPercentPlain, formatRupiah } from '$lib/format/currency';
import { salesChannelText } from '$lib/text/sales-channels';
import { termText } from '$lib/text/terms';

/** The store source is the branch's own counter; only it is fixed. */
export const KIND_STORE = 'store';

export const isStore = (row: SalesChannel): boolean => row.kind === KIND_STORE;

export type ChannelStatus = { label: string; tone: Tone; icon: string };

export function channelStatus(row: SalesChannel): ChannelStatus {
	if (!row.is_active) return { label: termText.inactive, tone: 'neutral', icon: 'circle-off' };
	return { label: termText.active, tone: 'success', icon: 'circle-check' };
}

export const commissionText = (row: SalesChannel): string => (Number(row.commission_percent) > 0 ? formatPercentPlain(row.commission_percent) : EMPTY_VALUE);

export function markupText(row: SalesChannel): string {
	if (row.price_markup_kind === 'amount') return Number(row.price_markup_amount) > 0 ? `+${formatRupiah(row.price_markup_amount)}` : EMPTY_VALUE;
	return Number(row.price_markup_percent) > 0 ? `+${formatPercentPlain(row.price_markup_percent)}` : EMPTY_VALUE;
}

export const percentText = (value: string | number): string => (Number(value) > 0 ? formatPercentPlain(value) : EMPTY_VALUE);

export const rupiahText = (value: string | number): string => (Number(value) > 0 ? formatRupiah(value) : EMPTY_VALUE);

export const externalRefText = (row: SalesChannel): string => (row.needs_external_ref ? salesChannelText.externalRefRequired : salesChannelText.externalRefOptional);

export const kindText = (row: SalesChannel): string => (isStore(row) ? salesChannelText.kindStore : salesChannelText.kindThirdParty);

export const salesChannelColumns: Column<SalesChannel>[] = [
	{ key: 'sumber', label: salesChannelText.source, align: 'left', value: (row) => row.label, sort: 'label' },
	{ key: 'jenis', label: salesChannelText.kind, align: 'left', value: kindText },
	{ key: 'nomor', label: salesChannelText.externalRef, align: 'left', value: externalRefText },
	{ key: 'kenaikan', label: salesChannelText.markup, value: markupText },
	{ key: 'komisi', label: salesChannelText.commission, value: commissionText, sort: 'commission' },
	{ key: 'status', label: termText.status, align: 'left', value: (row) => channelStatus(row).label, sort: 'active' }
];
