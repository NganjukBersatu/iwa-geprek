<script lang="ts">
	import type { CategoryGroupSales, CategorySales } from '$lib/api/types';
	import { access } from '$lib/auth/access.svelte';
	import { PAGES } from '$lib/nav/pages';
	import { menuGroupLabel } from '../../menu-categories/labels';
	import { formatNumber, formatRupiah } from '$lib/format/currency';
	import { categoryReportText } from '$lib/text/category-report';
	import { format } from '$lib/text/format';

	let { categories, groups }: { categories: CategorySales[]; groups: CategoryGroupSales[] } = $props();

	// Item tanpa kelompok tidak ikut total makanan dan minuman, jadi kartunya harus mengatakannya.
	const ungrouped = $derived(groups.find((total) => !total.group)?.qty ?? 0);
</script>

<div class="grid grid-cols-1 gap-3 tablet:grid-cols-3">
	{#each groups as total (total.group)}
		<div class="flex min-w-0 flex-col gap-1 rounded-lg border border-slate-100 bg-white p-4 wrap-break-word">
			<span class="text-xs font-semibold text-slate-500">{total.group ? format(categoryReportText.groupTotal, { group: menuGroupLabel(total.group) }) : categoryReportText.ungrouped}</span>
			<span class="text-xl font-semibold text-slate-800">{formatRupiah(total.revenue)}</span>
			<span class="text-xs text-slate-500">
				{#if !total.group && total.qty === 0}
					{categoryReportText.allGrouped}
				{:else}
					{format(categoryReportText.itemsSold, { count: formatNumber(total.qty, 0) })}
					{#if total.group && ungrouped > 0}
						· {format(categoryReportText.excludesUngrouped, { count: formatNumber(ungrouped, 0) })}
					{:else if !total.group && access.opens(PAGES.menuCategories.screen)}
						· <a href={PAGES.menuCategories.path} class="text-brand underline">{categoryReportText.markGroups}</a>
					{/if}
				{/if}
			</span>
		</div>
	{/each}
</div>

<div class="grid grid-cols-1 gap-3 tablet:grid-cols-2 laptop:grid-cols-4">
	{#each categories as row, index (row.category)}
		<a href="#kategori-{index}" class="flex min-w-0 flex-col gap-1 rounded-lg border border-slate-100 bg-white p-4 wrap-break-word hover:border-brand">
			<span class="text-xs font-semibold text-slate-500">{format(categoryReportText.totalOf, { category: row.category })}</span>
			<span class="text-xl font-semibold text-slate-800">{formatRupiah(row.revenue)}</span>
			<span class="text-xs text-slate-500">{format(categoryReportText.itemsSold, { count: formatNumber(row.qty, 0) })}</span>
		</a>
	{/each}
</div>
