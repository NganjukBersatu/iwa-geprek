<script lang="ts">
	import Card from '$lib/components/card/Card.svelte';
	import { formatNumber, formatRupiah } from '$lib/format/currency';
	import { categoryReportText } from '$lib/text/category-report';
	import { format } from '$lib/text/format';

	let { qty, total, paid }: { qty: number; total: string; paid: string } = $props();
</script>

<Card>
	<div class="flex flex-wrap items-center justify-between gap-3">
		<div>
			<h2 class="font-semibold text-slate-800">{categoryReportText.grandTotal}</h2>
			<p class="mt-1 text-xs text-slate-500">{format(categoryReportText.grandTotalCaption, { count: formatNumber(qty, 0) })}</p>
		</div>
		<p class="text-xl font-semibold text-slate-800">{formatRupiah(total)}</p>
	</div>
	{#if formatRupiah(paid) !== formatRupiah(total)}
		<p class="mt-3 text-xs text-slate-500">{format(categoryReportText.paidDifference, { amount: formatRupiah(paid) })}</p>
	{/if}
	<p class="mt-1 text-xs text-slate-500">{categoryReportText.roundingNote}</p>
</Card>
