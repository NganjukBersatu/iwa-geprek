import { termText } from '$lib/text/terms';
import type { ReplacementStatus } from '$lib/api/types';
import { EMPTY_VALUE } from '$lib/format/currency';
import { stockReportText } from '$lib/text/stock-report';
import { ingredientCountDetailText } from '$lib/text/ingredient-count-detail';
import type { StockRow } from '$lib/api/types';

export const REPLACEMENT: Record<ReplacementStatus, { label: string; tone: 'danger' | 'warning' | 'muted' }> = {
	replace: { label: termText.yes, tone: 'danger' },
	check: { label: stockReportText.review, tone: 'warning' },
	tolerated: { label: stockReportText.no, tone: 'muted' },
	used: { label: termText.usedStock, tone: 'muted' },
	uncounted: { label: EMPTY_VALUE, tone: 'muted' }
};

const USAGE_SPIKE = { label: ingredientCountDetailText.usageSpike, tone: 'warning' } as const;

/** Status ganti rugi satu baris; pemakaian bahan tidak langsung yang melonjak dibedakan dari pemakaian biasa. */
export const replacementOf = (row: StockRow) => (row.replacement_status === 'used' && row.usage_spike ? USAGE_SPIKE : REPLACEMENT[row.replacement_status]);
