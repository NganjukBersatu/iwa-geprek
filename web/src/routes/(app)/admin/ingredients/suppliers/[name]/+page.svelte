<script lang="ts">
	import { page } from '$app/state';
	import MoreButton from '$lib/components/button/MoreButton.svelte';
	import { receiptColumns } from '$lib/features/ingredient-receipts/columns';
	import IngredientReceiptsView from '$lib/features/ingredient-receipts/components/ReceiptsView.svelte';
	import { IngredientReceiptsState } from '$lib/features/ingredient-receipts/ingredient-receipts.svelte';
	import ManageShell from '$lib/features/manage/ManageShell.svelte';
	import { PAGES } from '$lib/nav/pages';
	import { format } from '$lib/text/format';
	import { supplierText } from '$lib/text/suppliers';

	const name = page.params['name'] as string;
	const receipts = new IngredientReceiptsState(name);
	const title = format(supplierText.receiptsOf, { name });
</script>

<ManageShell manage={receipts} filters={receipts.filters} {title} description={supplierText.receiptsOfDescription} loadingText={supplierText.loading} back={PAGES.suppliers}>
	{#snippet actions()}
		<MoreButton exporter={{ title, columns: receiptColumns, rows: () => receipts.exportRows() }} />
	{/snippet}
	{#snippet children()}
		<IngredientReceiptsView {receipts} />
	{/snippet}
</ManageShell>
