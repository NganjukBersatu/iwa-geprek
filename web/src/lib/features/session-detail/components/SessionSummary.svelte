<script lang="ts">
	import { dynamicStyle } from '$lib/motion/actions';
	import type { SessionHistoryRow } from '$lib/api/types';
	import Card from '$lib/components/card/Card.svelte';
	import FigureList from '$lib/components/card/FigureList.svelte';
	import { formatRupiah } from '$lib/format/currency';
	import { countFigures, drawerFigures, outsideFigures } from '../../session-history/reconciliation';
	import { sessionDetailText } from '$lib/text/session-detail';
	import { format } from '$lib/text/format';
	import { sessionHistoryText } from '$lib/text/session-history';

	let { row }: { row: SessionHistoryRow } = $props();

	const hasRevenue = $derived(Number(row.revenue) > 0);
	const cashShare = $derived(Number(row.revenue) > 0 ? Math.round((Number(row.cash_revenue) / Number(row.revenue)) * 100) : 0);
	const onlineShare = $derived(Number(row.revenue) > 0 ? Math.round((Number(row.online_revenue) / Number(row.revenue)) * 100) : 0);
	// Sisa setelah tunai dan penjualan online, supaya ketiganya selalu berjumlah 100.
	const nonCashShare = $derived(hasRevenue ? Math.max(100 - cashShare - onlineShare, 0) : 0);
</script>

<Card flush>
	<div class="flex flex-col gap-1.5 border-b border-brand-line bg-brand-soft p-4 tablet:p-5">
		<span class="text-xs font-medium text-brand-deep">{sessionDetailText.sessionRevenue}</span>
		<span class="text-2xl font-semibold text-slate-800">{formatRupiah(row.revenue)}</span>
		<div class="mt-2 flex h-3 w-full gap-0.5 overflow-hidden rounded-full bg-brand-tint" role="img" aria-label={format(sessionDetailText.cashSharePercent, { cash: cashShare, nonCash: nonCashShare, online: onlineShare })}>
			{#if hasRevenue}
				<div class="h-full bg-brand" use:dynamicStyle={{ width: `${cashShare}%` }}></div>
				<div class="h-full flex-1 bg-brand-accent"></div>
				<div class="h-full bg-brand-deep" use:dynamicStyle={{ width: `${onlineShare}%` }}></div>
			{/if}
		</div>
		<span class="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-xs font-medium text-brand-ink">
			<span class="inline-flex items-center gap-1.5"><span class="size-2.5 rounded-sm bg-brand" aria-hidden="true"></span>{format(sessionDetailText.cashPercentLabel, { percent: cashShare })}</span>
			<span class="inline-flex items-center gap-1.5"><span class="size-2.5 rounded-sm bg-brand-accent" aria-hidden="true"></span>{format(sessionDetailText.nonCashPercentLabel, { percent: nonCashShare })}</span>
			<span class="inline-flex items-center gap-1.5"><span class="size-2.5 rounded-sm bg-brand-deep" aria-hidden="true"></span>{format(sessionDetailText.onlinePercentLabel, { percent: onlineShare })}</span>
		</span>
		<span class="mt-1 text-xs text-brand-deep">{format(sessionDetailText.expenseLabel, { amount: formatRupiah(row.expenses) })}</span>
	</div>
	<div class="border-b border-slate-100 p-4 tablet:p-5">
		<FigureList title={sessionDetailText.drawerCash} figures={drawerFigures(row)} />
	</div>
	<div class="p-4 tablet:p-5">
		<FigureList title={sessionDetailText.outsideDrawer} figures={outsideFigures(row)} />
	</div>
	{#if !row.running}
		<div class="border-t border-slate-100 p-4 tablet:p-5">
			{#if row.cash_count?.length}
				<FigureList title={sessionHistoryText.countTitle} figures={countFigures(row)} />
			{:else}
				<p class="text-xs font-semibold text-slate-800">{sessionHistoryText.countTitle}</p>
				<p class="mt-1 text-xs text-slate-500">{sessionHistoryText.countNone}</p>
			{/if}
		</div>
	{/if}
</Card>
