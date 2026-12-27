<script lang="ts">
	import Button from '$lib/components/button/Button.svelte';
	import { categoryReportText } from '$lib/text/category-report';
	import type { CategoryState } from '../category.svelte';

	let { category }: { category: CategoryState } = $props();
</script>

<div class="flex flex-wrap gap-x-6 gap-y-2">
	<div class="flex flex-wrap items-center gap-2" role="group" aria-label={categoryReportText.view}>
		<span class="text-sm font-semibold text-slate-800">{categoryReportText.view}</span>
		<Button label={categoryReportText.viewTable} active={category.view === 'table'} onclick={() => (category.view = 'table')} />
		<Button label={categoryReportText.viewBars} active={category.view === 'bars'} onclick={() => (category.view = 'bars')} />
	</div>
	{#if category.view === 'bars'}
		<div class="flex flex-wrap items-center gap-2" role="group" aria-label={categoryReportText.orderBy}>
			<span class="text-sm font-semibold text-slate-800">{categoryReportText.orderBy}</span>
			<Button label={categoryReportText.byQuantity} active={category.metric === 'qty'} onclick={() => (category.metric = 'qty')} />
			<Button label={categoryReportText.byRevenue} active={category.metric === 'revenue'} onclick={() => (category.metric = 'revenue')} />
		</div>
	{/if}
</div>
