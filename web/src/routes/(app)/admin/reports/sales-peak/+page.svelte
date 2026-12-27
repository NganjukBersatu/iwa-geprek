<script lang="ts">
	import Card from '$lib/components/card/Card.svelte';
	import MoreButton from '$lib/components/button/MoreButton.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import ReportShell from '$lib/features/report/ReportShell.svelte';
	import { api } from '$lib/api';
	import RangeTableCard from '$lib/features/report/RangeTableCard.svelte';
	import { onlineSourceColumns } from '$lib/features/sales-peak/online-columns';
	import { channelDiscountReportText } from '$lib/text/channel-discount-report';
	import { termText } from '$lib/text/terms';
	import SalesBreakdown from '$lib/features/sales-breakdown/components/SalesBreakdown.svelte';
	import PeakCharts from '$lib/features/sales-peak/components/PeakCharts.svelte';
	import PeakInsights from '$lib/features/sales-peak/components/PeakInsights.svelte';
	import PeakTable from '$lib/features/sales-peak/components/PeakTable.svelte';
	import { peakColumns } from '$lib/features/sales-peak/columns';
	import { SalesPeakState } from '$lib/features/sales-peak/peak.svelte';
	import { pageText } from '$lib/text/pages';

	const peak = new SalesPeakState();
</script>

<ReportShell report={peak} title={pageText.salesPeakTitle} description={pageText.salesPeakDescription}>
	{#snippet extra()}
		<MoreButton exporter={{ title: pageText.exportTitles.salesPeak, columns: peakColumns(peak.unitName), rows: async () => peak.data?.rows ?? [] }} />
	{/snippet}
	{#snippet children(data)}
		{#if data.total_transactions === 0}
			<Card><Notice class="px-0!" title={pageText.noSales} text={pageText.noTransactionsHint} /></Card>
		{:else}
			<PeakInsights {peak} />
			<PeakCharts {peak} />
			<PeakTable {peak} />
			<SalesBreakdown query={{ branch: peak.query.branch, range: peak.query.range }} periodLabel={peak.periodLabel} />
			<RangeTableCard
				query={{ branch: peak.query.branch, range: peak.query.range }}
				title={channelDiscountReportText.sourceTitle}
				description="{peak.periodLabel} · {termText.productCostOnly} {channelDiscountReportText.receivedNote}"
				empty={channelDiscountReportText.sourceEmpty}
				columns={onlineSourceColumns}
				rowKey={(row) => row.source}
				trailing="diterima"
				fetchRows={async (params) => (await api.reports.onlineSources(params)).rows}
			/>
		{/if}
	{/snippet}
</ReportShell>
