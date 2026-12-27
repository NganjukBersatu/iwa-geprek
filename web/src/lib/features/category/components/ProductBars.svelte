<script lang="ts">
	import type { MenuSales } from '$lib/api/types';
	import { chartPalette, rankBarOptions } from '$lib/charts/theme';
	import Chart from '$lib/components/chart/Chart.svelte';
	import { formatNumber, formatRupiah } from '$lib/format/currency';
	import { categoryReportText } from '$lib/text/category-report';
	import { format } from '$lib/text/format';
	import type { CategoryState } from '../category.svelte';

	let { category, name, menus }: { category: CategoryState; name: string; menus: MenuSales[] } = $props();

	const chart = $derived.by(() => {
		const byQuantity = category.metric === 'qty';
		const show = byQuantity ? (value: number) => format(categoryReportText.itemCount, { count: formatNumber(value, 0) }) : formatRupiah;
		const rows = menus.map((menu) => ({ name: menu.name, value: Number(menu[category.metric]) })).sort((a, b) => b.value - a.value);
		return {
			options: rankBarOptions(
				byQuantity ? categoryReportText.byQuantity : categoryReportText.byRevenue,
				rows.map((row) => row.name),
				rows.map((row) => row.value),
				chartPalette.income,
				show,
				byQuantity ? categoryReportText.bestSelling : categoryReportText.highest
			),
			label: format(categoryReportText.rankingLabel, { category: name, items: rows.map((row) => `${row.name} ${show(row.value)}`).join(', ') })
		};
	});
</script>

<div class="p-4 tablet:p-5">
	<Chart options={chart.options} label={chart.label} period={category.periodLabel} height={Math.max(menus.length * 48, 96)} empty={menus.length === 0} />
</div>
