<script lang="ts">
	import { api } from '$lib/api';
	import type { IngredientMovement } from '$lib/api/types';
	import { userMessage } from '$lib/api/user-message';
	import Button from '$lib/components/button/Button.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import Pager from '$lib/components/pager/Pager.svelte';
	import { pageSize } from '$lib/components/pager/size.svelte';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import { ingredientText } from '$lib/text/ingredients';
	import { historyColumns, historySummary } from '../history-columns';

	// Saldo ikut menjadi pemicu muat ulang, supaya riwayat mengikuti pergerakan yang baru masuk.
	let { id, balance }: { id: string; balance: unknown } = $props();

	let items = $state<IngredientMovement[]>([]);
	let total = $state(0);
	let page = $state(1);
	let loading = $state(true);
	let error = $state('');
	let attempt = $state(0);

	$effect(() => {
		void [balance, attempt];
		const params = { ingredient_id: id, page, size: pageSize.value };
		let current = true;
		loading = true;
		error = '';
		api.ingredientMovements
			.list(params)
			.then((found) => {
				if (!current) return;
				items = found.items;
				total = found.total;
				loading = false;
			})
			.catch((failure) => {
				if (!current) return;
				error = userMessage(failure, ingredientText.historyFailed);
				loading = false;
			});
		return () => (current = false);
	});
</script>

<Card flush>
	<CardHeader divided title={ingredientText.historyTitle} description={ingredientText.historyDescription} />
	{#if error}
		<div class="flex flex-col items-start gap-3 p-4">
			<Banner tone="warning" icon="alert-triangle">{error}</Banner>
			<Button label={ingredientText.historyRetry} icon="refresh" variant="tertiary" onclick={() => attempt++} />
		</div>
	{:else if !loading && total === 0}
		<Notice text={ingredientText.historyEmpty} />
	{:else}
		<DataTable columns={historyColumns} rows={items} rowKey={(row) => row.id} {loading} trailing="jumlah" summary={historySummary} />
		<div class="border-t border-slate-100 px-4 pb-4 tablet:px-5">
			<Pager {page} {total} unit="catatan" disabled={loading} onchange={(next) => (page = next)} />
		</div>
	{/if}
</Card>
