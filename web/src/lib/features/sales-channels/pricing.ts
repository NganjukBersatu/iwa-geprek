import type { SalesChannelPricesSave } from '$lib/api/types';

export const MARKUP_PERCENT = 'percent';
export const MARKUP_AMOUNT = 'amount';
/** Pembulatan yang bisa dipilih admin, dalam rupiah; 0 berarti tidak dibulatkan. */
export const ROUNDING_STEPS = [0, 100, 500, 1000] as const;

type Markup = Pick<SalesChannelPricesSave, 'price_markup_kind' | 'price_markup_percent' | 'price_markup_amount' | 'price_rounding'>;

/** Pratinjau harga sebelum disimpan, sama dengan aturan server di app/core/orders/sales_channels.auto_price; yang disimpan selalu dihitung ulang server. */
export function previewPrice(branchPrice: number, markup: Markup): number {
	const raised =
		markup.price_markup_kind === MARKUP_AMOUNT
			? branchPrice + Number(markup.price_markup_amount)
			: (branchPrice * (100 + Number(markup.price_markup_percent))) / 100;
	const step = Number(markup.price_rounding);
	if (step <= 0) return Math.round(raised);
	return Math.ceil(Math.round(raised * 100) / 100 / step) * step;
}
