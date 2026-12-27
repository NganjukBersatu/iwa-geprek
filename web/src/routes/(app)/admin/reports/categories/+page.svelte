<script lang="ts">
	import type { CategoryReport } from '$lib/api/types';
	import Button from '$lib/components/button/Button.svelte';
	import MoreButton from '$lib/components/button/MoreButton.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import DateRangeBar from '$lib/components/filter/DateRangeBar.svelte';
	import DayStepper from '$lib/components/filter/DayStepper.svelte';
	import SkeletonPage from '$lib/components/skeleton/SkeletonPage.svelte';
	import { CATEGORY_RANGE, CategoryState } from '$lib/features/category/category.svelte';
	import CategoryCard from '$lib/features/category/components/CategoryCard.svelte';
	import CategoryShare from '$lib/features/category/components/CategoryShare.svelte';
	import DiscountBreakdown from '$lib/features/category/components/DiscountBreakdown.svelte';
	import CategoryTotals from '$lib/features/category/components/CategoryTotals.svelte';
	import RevenueTotal from '$lib/features/category/components/RevenueTotal.svelte';
	import GrandTotal from '$lib/features/category/components/GrandTotal.svelte';
	import UnsoldList from '$lib/features/category/components/UnsoldList.svelte';
	import ViewSwitch from '$lib/features/category/components/ViewSwitch.svelte';
	import OrdersWithoutLinesNotice from '$lib/features/report/OrdersWithoutLinesNotice.svelte';
	import ReportShell from '$lib/features/report/ReportShell.svelte';
	import { categoryReportText } from '$lib/text/category-report';
	import { format } from '$lib/text/format';
	import { listText } from '$lib/text/lists';
	import { pageText } from '$lib/text/pages';
	import { termText } from '$lib/text/terms';

	const category = new CategoryState();
</script>

{#snippet summary(data: CategoryReport)}
	<CategoryTotals categories={data.categories} groups={data.groups} />
	<CategoryShare categories={data.categories} period={category.periodLabel} />
	<DiscountBreakdown {data} />
{/snippet}

{#snippet products(data: CategoryReport)}
	<ViewSwitch {category} />
	{#each data.categories as row, index (row.category)}
		<CategoryCard {category} {row} {index} />
	{/each}
	<GrandTotal qty={data.total_qty} total={data.total_revenue} paid={data.sales_total} />
	<p class="text-xs text-slate-500">{termText.productCostOnly}</p>
{/snippet}

<ReportShell report={category} title={pageText.categoriesReportTitle} description={pageText.categoriesReportDescription}>
	{#snippet extra()}
		<MoreButton exporter={category.exporters} />
	{/snippet}
	{#snippet bar()}
		<DateRangeBar filters={category.filters} key={CATEGORY_RANGE} fallback="today" />
		<DayStepper filters={category.filters} key={CATEGORY_RANGE} previousLabel={categoryReportText.previousDay} nextLabel={categoryReportText.nextDay} />
	{/snippet}
	{#snippet children(data)}
		{#if category.stale}
			<SkeletonPage label={format(listText.reportLoadingPeriod, { period: category.periodLabel })} />
		{:else}
			<div class="flex flex-col gap-4 tablet:gap-6">
				<RevenueTotal period={{ from: data.start, to: data.end }} qty={data.total_qty} total={data.total_revenue} />
				<OrdersWithoutLinesNotice count={data.orders_without_lines} revenue={data.revenue_without_lines} />
				{#if data.categories.length === 0}
					<Card flush>
						<Notice title={categoryReportText.noSalesTitle} text={categoryReportText.noSales}>
							<Button label={categoryReportText.showLast30} onclick={() => category.filters.set(CATEGORY_RANGE, { preset: 'last30' })} />
						</Notice>
					</Card>
				{:else if data.start === data.end}
					<!-- Satu hari: baris per produk dan totalnya didahulukan, ringkasan kelompok menyusul. -->
					{@render products(data)}
					{@render summary(data)}
					<UnsoldList {category} />
				{:else}
					{@render summary(data)}
					{@render products(data)}
					<UnsoldList {category} />
				{/if}
			</div>
		{/if}
	{/snippet}
</ReportShell>
