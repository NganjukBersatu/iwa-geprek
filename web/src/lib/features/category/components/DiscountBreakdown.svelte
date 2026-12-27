<script lang="ts">
	import type { CategoryReport } from '$lib/api/types';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import { formatNumber, formatRupiah } from '$lib/format/currency';
	import { categoryReportText } from '$lib/text/category-report';
	import { format } from '$lib/text/format';

	let { data }: { data: CategoryReport } = $props();

	const columns = [
		{ key: 'sumber', label: categoryReportText.discountSource, align: 'left' as const, value: (row: { label: string }) => row.label },
		{ key: 'nilai', label: categoryReportText.discountAmount, value: (row: { amount: string }) => formatRupiah(row.amount), class: () => 'font-semibold' }
	];
	const free = $derived({
		count: data.menus.reduce((sum, menu) => sum + menu.free_qty, 0),
		value: data.menus.reduce((sum, menu) => sum + Number(menu.free_value), 0)
	});
</script>

<Card flush>
	<CardHeader divided title={categoryReportText.discountTitle} description={categoryReportText.discountCaption} />
	{#if data.discounts.length === 0}
		<Notice text={categoryReportText.noDiscount} />
	{:else}
		<DataTable {columns} rows={data.discounts} rowKey={(row) => row.label} trailing="nilai" totals={{ sumber: categoryReportText.discountTotal, nilai: formatRupiah(data.discount_total) }} />
		<p class="px-4 py-3 text-xs text-slate-500 tablet:px-5">{format(categoryReportText.freeSummary, { count: formatNumber(free.count, 0), amount: formatRupiah(free.value) })}</p>
	{/if}
</Card>
