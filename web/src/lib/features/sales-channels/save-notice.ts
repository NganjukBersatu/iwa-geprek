import type { SalesChannelPricesSaved, SalesChannelSaved } from '$lib/api/types';
import { toast } from '$lib/components/feedback/toast.svelte';
import { format } from '$lib/text/format';
import { salesChannelText } from '$lib/text/sales-channels';

/** After a save across branches: how many branches hold it, and every branch left alone with its reason, which stays until closed. */
export function announceSave(saved: SalesChannelSaved): void {
	if (saved.branches > 1) toast.show(format(salesChannelText.savedInBranches, { name: saved.channel.label, count: saved.branches }));
	if (saved.skipped.length === 0) return;
	const details = saved.skipped.map((item) => format(salesChannelText.skippedBranch, { branch: item.outlet_name, reason: item.reason })).join(' ');
	toast.show(format(salesChannelText.skippedBranches, { count: saved.skipped.length, details }), 'error');
}

/** After saving a price list across branches: how many branches hold it, and every branch left alone with its reason. */
export function announcePricesSaved(name: string, saved: SalesChannelPricesSaved): void {
	if (saved.branches > 1) toast.show(format(salesChannelText.savedInBranches, { name, count: saved.branches }));
	if (saved.skipped.length === 0) return;
	const details = saved.skipped.map((item) => format(salesChannelText.skippedBranch, { branch: item.outlet_name, reason: item.reason })).join(' ');
	toast.show(format(salesChannelText.skippedBranches, { count: saved.skipped.length, details }), 'error');
}
