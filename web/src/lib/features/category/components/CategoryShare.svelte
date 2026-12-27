<script lang="ts">
	import type { CategorySales } from '$lib/api/types';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import ShareBar from '$lib/components/chart/ShareBar.svelte';
	import { formatPercentPlain, formatRupiah } from '$lib/format/currency';
	import { categoryReportText } from '$lib/text/category-report';
	import { format } from '$lib/text/format';

	let { categories, period }: { categories: CategorySales[]; period: string } = $props();

	const top = $derived(categories[0]!);
	const max = $derived(Math.max(...categories.map((row) => Number(row.revenue))));
</script>

<Card flush>
	<CardHeader divided title={categoryReportText.perCategory} description="{period} · {format(categoryReportText.perCategoryCaption, { category: top.category })}" />
	<ul class="flex flex-col gap-3 p-4 tablet:p-5">
		{#each categories as row (row.category)}
			<li class="flex flex-col gap-1 text-sm text-slate-800">
				<span class="flex flex-wrap justify-between gap-x-3">
					<span class="min-w-0 wrap-break-word">{row.category}</span>
					<span class="font-semibold">{formatRupiah(row.revenue)} · {formatPercentPlain(row.revenue_percent)}</span>
				</span>
				<ShareBar value={max > 0 ? (Number(row.revenue) / max) * 100 : 0} />
			</li>
		{/each}
	</ul>
</Card>
