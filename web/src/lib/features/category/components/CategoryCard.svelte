<script lang="ts">
	import type { CategorySales } from '$lib/api/types';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import { formatRange } from '$lib/date/range';
	import { formatNumber, formatRupiah } from '$lib/format/currency';
	import { categoryReportText } from '$lib/text/category-report';
	import { format } from '$lib/text/format';
	import { termText } from '$lib/text/terms';
	import type { CategoryState } from '../category.svelte';
	import { breakdownTotals, menuBreakdownColumns, menuColumns } from '../columns';
	import Button from '$lib/components/button/Button.svelte';
	import { menuGroupLabel } from '../../menu-categories/labels';
	import ChangeBadge from './ChangeBadge.svelte';
	import ProductBars from './ProductBars.svelte';
	import ProfitCell from './ProfitCell.svelte';

	let { category, row, index }: { category: CategoryState; row: CategorySales; index: number } = $props();

	const menus = $derived(category.menusOf(row.category));
	let breakdown = $state(false);
	const name = $derived(row.menu_group ? format(categoryReportText.categoryWithGroup, { category: row.category, group: menuGroupLabel(row.menu_group) }) : row.category);
	const previous = $derived(category.data ? formatRange({ from: category.data.previous_start, to: category.data.previous_end }) : '');
</script>

<section id="kategori-{index}" tabindex="-1" class="scroll-mt-20">
	<Card flush>
		<CardHeader class="px-4 pt-4 tablet:px-5 tablet:pt-5" title={format(categoryReportText.categoryHeading, { number: index + 1, category: name })} description={format(categoryReportText.comparedWith, { previous })} />
		<div class="flex flex-wrap items-center gap-2 border-b border-slate-100 px-4 py-3 text-xs text-slate-500 tablet:px-5">
			<span>{termText.grossProfit} <span class="font-semibold text-slate-800"><ProfitCell profit={row.profit} complete={row.cost_complete} /></span></span>
			<ChangeBadge {row} />
		</div>
		{#if category.view === 'bars'}
			<ProductBars {category} name={row.category} {menus} />
		{:else}
			<div class="flex flex-wrap items-center gap-2 px-4 py-3 tablet:px-5" role="group" aria-label={categoryReportText.breakdown}>
				<Button label={categoryReportText.summary} active={!breakdown} onclick={() => (breakdown = false)} />
				<Button label={categoryReportText.fullDiscountFree} active={breakdown} onclick={() => (breakdown = true)} />
			</div>
			<DataTable
				sort={category.menuSort}
				columns={breakdown ? menuBreakdownColumns : menuColumns}
				rows={menus}
				rowKey={(menu) => menu.menu_item_id ?? menu.name}
				trailing="omzet"
				totals={breakdown ? { menu: categoryReportText.total, ...breakdownTotals(menus), omzet: formatRupiah(row.revenue) } : { menu: categoryReportText.total, qty: formatNumber(row.qty, 0), omzet: formatRupiah(row.revenue) }}
			/>
			{#if breakdown}
				<p class="px-4 py-3 text-xs text-slate-500 tablet:px-5">{categoryReportText.freeNote}</p>
			{/if}
		{/if}
	</Card>
</section>
