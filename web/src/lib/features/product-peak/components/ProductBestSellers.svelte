<script lang="ts">
	import { chartPalette, rankBarOptions } from '$lib/charts/theme';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import Chart from '$lib/components/chart/Chart.svelte';
	import { formatNumber } from '$lib/format/currency';
	import { format } from '$lib/text/format';
	import { productPeakText } from '$lib/text/product-peak';
	import type { ProductPeakState } from '../peak.svelte';

	let { peak }: { peak: ProductPeakState } = $props();

	const products = $derived(peak.data?.bestSellers ?? []);

	const chart = $derived.by(() => {
		const show = (value: number) => format(productPeakText.itemCount, { count: formatNumber(value, 0) });
		const names = products.map((product) => product.menu_item_name);
		const quantities = products.map((product) => product.total_qty);
		return {
			options: rankBarOptions(productPeakText.quantitySold, names, quantities, chartPalette.income, show, productPeakText.bestSelling),
			label: format(productPeakText.bestSellersSummary, { items: products.map((product) => `${product.menu_item_name} ${show(product.total_qty)}`).join(', ') })
		};
	});
</script>

{#if peak.data}
	<Card>
		<CardHeader
			class="mb-4"
			title={productPeakText.bestSellersTitle}
			description={format(productPeakText.bestSellersCaption, { count: products.length, search: peak.search ? ` · disaring \"${peak.search}\"` : '' })}
		/>

		{#if products.length === 0}
			<Notice text={peak.data.product_count === 0 ? productPeakText.noSales : productPeakText.noMatch} />
		{:else}
			<Chart options={chart.options} label={chart.label} period={peak.periodLabel} height={Math.max(products.length * 48, 96)} />
		{/if}
	</Card>
{/if}
