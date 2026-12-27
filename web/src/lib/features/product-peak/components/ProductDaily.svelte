<script lang="ts">
	import { barSeries, baseChartOptions, chartPalette, axisTooltip } from '$lib/charts/theme';
	import Button from '$lib/components/button/Button.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import Chart from '$lib/components/chart/Chart.svelte';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import { formatDayMonth, formatWeekdayDate } from '$lib/date/range';
	import { formatNumber } from '$lib/format/currency';
	import { format } from '$lib/text/format';
	import { productPeakText } from '$lib/text/product-peak';
	import type { ProductPeakState } from '../peak.svelte';

	let { peak }: { peak: ProductPeakState } = $props();

	const count = (value: number) => formatNumber(value, 0);
	const items = (value: number) => format(productPeakText.itemCount, { count: count(value) });
	const columns = [
		{ key: 'produk', label: productPeakText.product, align: 'left' as const, value: (row: { menu_item_name: string }) => row.menu_item_name },
		{ key: 'qty', label: productPeakText.quantitySold, value: (row: { qty: number }) => count(row.qty), class: () => 'font-semibold' }
	];

	const days = $derived(peak.data?.daily ?? []);
	// Sebelum ada batang yang dipilih, rincian menunjukkan hari terakhir yang ada penjualannya.
	let picked = $state('');
	const index = $derived.by(() => {
		const chosen = days.findIndex((day) => day.date === picked);
		if (chosen >= 0) return chosen;
		const sold = days.findLastIndex((day) => day.qty > 0);
		return sold >= 0 ? sold : days.length - 1;
	});
	const selected = $derived(days[index]);

	const select = (next: number) => {
		picked = days[next]?.date ?? picked;
	};

	const chart = $derived.by(() => {
		const base = baseChartOptions();
		return {
			options: {
				...base,
				legend: undefined,
				tooltip: { ...base.tooltip, formatter: axisTooltip(items, days.map((day) => formatWeekdayDate(day.date))) },
				xAxis: { ...base.xAxis, data: days.map((day) => formatDayMonth(day.date)) },
				yAxis: { ...base.yAxis, axisLabel: { ...base.yAxis.axisLabel, formatter: count } },
				series: [barSeries(productPeakText.quantitySold, days.map((day) => day.qty), chartPalette.income)]
			},
			label: format(productPeakText.dailySummary, { items: days.map((day) => `${formatDayMonth(day.date)} ${items(day.qty)}`).join(', ') })
		};
	});
</script>

{#if selected}
	<Card>
		<CardHeader class="mb-4" title={productPeakText.dailyTitle} description={format(productPeakText.dailyCaption, { search: peak.search ? ` · disaring "${peak.search}"` : '' })} />

		<Chart options={chart.options} label={chart.label} period={peak.periodLabel} onselect={select} />

		<div class="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-4">
			<h3 class="text-sm font-semibold text-slate-800" aria-live="polite">{format(productPeakText.dailyDetail, { date: formatWeekdayDate(selected.date), count: count(selected.qty) })}</h3>
			<div class="flex gap-2">
				<Button label={productPeakText.previousDay} icon="arrow-left" iconOnly disabled={index <= 0} onclick={() => select(index - 1)} />
				<Button label={productPeakText.nextDay} icon="arrow-right" iconOnly disabled={index >= days.length - 1} onclick={() => select(index + 1)} />
			</div>
		</div>

		{#if selected.products.length === 0}
			<Notice text={productPeakText.dailyNoSales} />
		{:else}
			<DataTable {columns} rows={selected.products} rowKey={(row) => row.menu_item_name} trailing="qty" />
		{/if}
	</Card>
{/if}
