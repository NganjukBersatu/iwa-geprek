<script lang="ts">
	import Card from '$lib/components/card/Card.svelte';
	import { formatRange, todayIso, type DateRange } from '$lib/date/range';
	import { formatNumber, formatRupiah } from '$lib/format/currency';
	import { categoryReportText } from '$lib/text/category-report';
	import { format } from '$lib/text/format';

	let { period, qty, total }: { period: DateRange; qty: number; total: string } = $props();

	const title = $derived(
		period.from === todayIso() && period.to === period.from ? categoryReportText.revenueToday : format(categoryReportText.revenueOf, { period: formatRange(period) })
	);
</script>

<Card>
	<h2 class="text-sm font-semibold text-slate-500">{title}</h2>
	<p class="mt-1 text-2xl font-semibold wrap-break-word text-slate-800">{formatRupiah(total)}</p>
	<p class="mt-1 text-xs text-slate-500">{format(categoryReportText.itemsSold, { count: formatNumber(qty, 0) })}</p>
</Card>
