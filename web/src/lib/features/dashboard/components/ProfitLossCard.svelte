<script lang="ts">
	import { PAGES } from '$lib/nav/pages';
	import Button from '$lib/components/button/Button.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import FigureList from '$lib/components/card/FigureList.svelte';
	import MetricTile from '$lib/components/card/MetricTile.svelte';
	import { formatNumber, formatRupiah } from '$lib/format/currency';
	import type { DashboardState } from '../dashboard.svelte';
	import { termText } from '$lib/text/terms';
	import { dashboardCardText } from '$lib/text/dashboard-cards';
	import { format } from '$lib/text/format';
	import RichText from '$lib/components/text/RichText.svelte';

	let { dashboard }: { dashboard: DashboardState } = $props();

	let detail = $state(false);

	const report = $derived(dashboard.profitLoss);

	function examples(names: string[]): string {
		return `${names.slice(0, 6).join(', ')}${names.length > 6 ? ', …' : ''}`;
	}

	function percent(value: string | null): string {
		return value === null ? '—' : `${formatNumber(value, 1)}%`;
	}
</script>

{#if report}
	{@const loss = Number(report.gross_profit) < 0}
	<Card>
		<CardHeader class="mb-4" title={dashboardCardText.profitAndLoss} description={format(dashboardCardText.profitAndLossFormula, { period: dashboard.periodLabel })}>
			{#snippet actions()}
				<Button label={detail ? dashboardCardText.closeDetails : dashboardCardText.details} onclick={() => (detail = !detail)} />
			{/snippet}
		</CardHeader>

		<div class="grid grid-cols-1 gap-3 tablet:grid-cols-3">
			<MetricTile tone="brand" label={termText.revenue} value={formatRupiah(report.revenue)} note="{report.transaction_count} transaksi" />
			<MetricTile label={dashboardCardText.costOfGoodsSold} value={formatRupiah(report.cost_of_goods_sold)} note={format(dashboardCardText.soldCostNote, { product: formatRupiah(report.product_cost), other: formatRupiah(Number(report.cost_of_goods_sold) - Number(report.product_cost)) })} />
			<MetricTile
				tone={loss ? 'danger' : 'success'}
				label={dashboardCardText.grossProfit}
				value={formatRupiah(report.gross_profit)}
				note={report.gross_margin_percent === null ? '—' : format(dashboardCardText.marginOfRevenue, { percent: percent(report.gross_margin_percent) })}
				negative={loss}
			/>
		</div>

		{#if report.orders_without_lines > 0}
			<p class="mt-3 rounded-lg bg-warning-50 px-3 py-2 text-xs text-warning-700">
				<i class="ti ti-alert-triangle" aria-hidden="true"></i>
				<RichText template={dashboardCardText.ordersWithoutLinesNote} values={{ count: formatNumber(report.orders_without_lines, 0), revenue: formatRupiah(report.revenue_without_lines), effect: dashboardCardText.higherThanActual }} />
			</p>
		{/if}
		{#if report.lines_without_cost > 0}
			<p class="mt-3 rounded-lg bg-warning-50 px-3 py-2 text-xs text-warning-700">
				<i class="ti ti-alert-triangle" aria-hidden="true"></i>
				<RichText template={dashboardCardText.costIncompleteNote} values={{ count: report.lines_without_cost, examples: report.items_without_cost.length ? `: ${examples(report.items_without_cost)}` : '', effect: dashboardCardText.higherThanActual }} />
			</p>
		{/if}

		{#if report.usage_without_price.length > 0}
			<p class="mt-3 rounded-lg bg-warning-50 px-3 py-2 text-xs text-warning-700">
				<i class="ti ti-alert-triangle" aria-hidden="true"></i>
				<RichText template={dashboardCardText.usageWithoutPriceNote} values={{ names: examples(report.usage_without_price), effect: dashboardCardText.higherThanActual, page: format(dashboardCardText.pricePages, { ingredients: PAGES.ingredients.label, indirect: PAGES.indirectIngredients.label }) }} />
			</p>
		{/if}

		{#if detail}
			<div class="mt-4">
				<FigureList
					figures={[
						{ label: dashboardCardText.revenueValid, value: formatRupiah(report.revenue) },
						{ label: dashboardCardText.minusCostOfGoods, value: formatRupiah(report.product_cost) },
						{ label: dashboardCardText.minusIndirectUsage, value: formatRupiah(report.indirect_usage) },
						{ label: dashboardCardText.minusWaste, value: formatRupiah(report.waste) },
						{ label: dashboardCardText.minusRnd, value: formatRupiah(report.rnd) },
						{ label: dashboardCardText.minusCountDifference, value: formatRupiah(report.count_difference) },
						{ label: dashboardCardText.minusRecountDifference, value: formatRupiah(report.recount_difference) },
						{ label: dashboardCardText.grossProfitLine, value: formatRupiah(report.gross_profit), emphasis: loss ? 'bad' : 'good' }
					]}
				/>
			</div>
		{/if}
	</Card>
{/if}
