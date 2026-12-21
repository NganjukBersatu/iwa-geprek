<script lang="ts">
	import { api } from '$lib/api';
	import type { IngredientCardChange } from '$lib/api/types';
	import type { IngredientCardChangeParams } from '$lib/api/ingredientMovements';
	import { userMessage } from '$lib/api/user-message';
	import Button from '$lib/components/button/Button.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import Pager from '$lib/components/pager/Pager.svelte';
	import { pageSize } from '$lib/components/pager/size.svelte';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import type { Column } from '$lib/components/table/types';
	import { ingredientText } from '$lib/text/ingredients';

	/** Jejak perubahan catatan stok yang ditulis trigger database: perubahan satu catatan, atau catatan bahan yang dihapus. */
	let {
		filter,
		columns,
		trailing,
		title,
		description,
		empty,
		failed,
		reload
	}: {
		filter: Omit<IngredientCardChangeParams, 'page' | 'size'>;
		columns: Column<IngredientCardChange>[];
		trailing?: string;
		title: string;
		description: string;
		empty: string;
		failed: string;
		/** Nilai apa pun yang berubah setelah catatan disimpan, supaya jejak baru langsung termuat. */
		reload?: unknown;
	} = $props();

	let items = $state<IngredientCardChange[]>([]);
	let total = $state(0);
	let page = $state(1);
	let loading = $state(true);
	let error = $state('');
	let attempt = $state(0);

	$effect(() => {
		void [reload, attempt];
		const params = { ...filter, page, size: pageSize.value };
		let current = true;
		loading = true;
		error = '';
		api.ingredientMovements
			.changes(params)
			.then((found) => {
				if (!current) return;
				items = found.items;
				total = found.total;
				loading = false;
			})
			.catch((failure) => {
				if (!current) return;
				error = userMessage(failure, failed);
				loading = false;
			});
		return () => (current = false);
	});
</script>

<Card flush>
	<CardHeader divided {title} {description} />
	{#if error}
		<div class="flex flex-col items-start gap-3 p-4">
			<Banner tone="warning" icon="alert-triangle">{error}</Banner>
			<Button label={ingredientText.historyRetry} icon="refresh" variant="tertiary" onclick={() => attempt++} />
		</div>
	{:else if !loading && total === 0}
		<Notice text={empty} />
	{:else}
		<DataTable {columns} rows={items} rowKey={(row) => row.id} {loading} {trailing} />
		<div class="border-t border-slate-100 px-4 pb-4 tablet:px-5">
			<Pager {page} {total} unit="catatan" disabled={loading} onchange={(next) => (page = next)} />
		</div>
	{/if}
</Card>
