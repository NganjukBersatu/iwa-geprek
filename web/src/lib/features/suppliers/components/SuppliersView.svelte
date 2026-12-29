<script lang="ts">
	import { goto } from '$app/navigation';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import { supplierPath } from '$lib/nav/pages';
	import { supplierText } from '$lib/text/suppliers';
	import { supplierColumns } from '../columns';
	import type { SuppliersState } from '../suppliers.svelte';

	let { suppliers }: { suppliers: SuppliersState } = $props();
</script>

<Card flush>
	<CardHeader divided title={supplierText.listTitle} description={supplierText.listDescription} />
	{#if !suppliers.loading && suppliers.items.length === 0}
		<Notice title={supplierText.emptyTitle} text={supplierText.emptyText} />
	{:else}
		<DataTable columns={supplierColumns} rows={suppliers.items} rowKey={(row) => row.id} loading={suppliers.loading} trailing="belanja" onopen={(row) => void goto(supplierPath(row.supplier_name))} />
	{/if}
</Card>
