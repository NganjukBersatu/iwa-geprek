<script lang="ts">
	import MoreButton from '$lib/components/button/MoreButton.svelte';
	import ManageShell from '$lib/features/manage/ManageShell.svelte';
	import { supplierColumns } from '$lib/features/suppliers/columns';
	import SuppliersView from '$lib/features/suppliers/components/SuppliersView.svelte';
	import { SuppliersState } from '$lib/features/suppliers/suppliers.svelte';
	import { supplierText } from '$lib/text/suppliers';

	const suppliers = new SuppliersState();
</script>

<ManageShell manage={suppliers} filters={suppliers.filters} title={supplierText.title} description={supplierText.description} loadingText={supplierText.loading}>
	{#snippet actions()}
		<MoreButton exporter={{ title: supplierText.title, columns: supplierColumns, rows: () => suppliers.exportRows() }} />
	{/snippet}
	{#snippet children()}
		<SuppliersView {suppliers} />
	{/snippet}
</ManageShell>
