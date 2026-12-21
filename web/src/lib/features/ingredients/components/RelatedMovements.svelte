<script lang="ts">
	import { goto } from '$app/navigation';
	import { api } from '$lib/api';
	import type { Ingredient, IngredientMovement } from '$lib/api/types';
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
	import { formatNumber } from '$lib/format/currency';
	import { format } from '$lib/text/format';
	import { ingredientText } from '$lib/text/ingredients';

	/** Catatan lain sejenis dari bahan yang sama di rincian satu catatan; baris yang sedang dibuka ditandai. */
	let {
		movement,
		kind,
		columns,
		trailing,
		title,
		description,
		empty,
		failed,
		path,
		averageText
	}: {
		movement: IngredientMovement;
		/** Nilai saringan `kind` daftar pergerakan bahan. */
		kind: string;
		columns: Column<IngredientMovement>[];
		trailing: string;
		title: string;
		description: string;
		empty: string;
		failed: string;
		path: (id: string) => string;
		/** Diisi untuk menampilkan harga rata-rata bahan saat ini di atas tabel ({price}, {unit}). */
		averageText?: string;
	} = $props();

	let items = $state<IngredientMovement[]>([]);
	let ingredient = $state<Ingredient | null>(null);
	let total = $state(0);
	let page = $state(1);
	let loading = $state(true);
	let error = $state('');
	let attempt = $state(0);

	$effect(() => {
		const ingredientId = movement.ingredient_id;
		// Jumlah dan harga ikut memicu muat ulang setelah catatan ini diubah.
		void [movement.qty, movement.unit_price, attempt];
		if (!ingredientId) return;
		let current = true;
		loading = true;
		error = '';
		Promise.all([api.ingredientMovements.list({ kind, ingredient_id: ingredientId, page, size: pageSize.value }), averageText ? api.ingredients.detail(ingredientId) : Promise.resolve(null)])
			.then(([found, own]) => {
				if (!current) return;
				items = found.items;
				total = found.total;
				ingredient = own;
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
	{#if averageText && ingredient && !error}
		<p class="border-b border-slate-100 px-4 py-3 text-sm text-slate-600 tablet:px-5">
			{format(averageText, { price: formatNumber(ingredient.unit_price), unit: ingredient.unit })}
		</p>
	{/if}
	{#if error}
		<div class="flex flex-col items-start gap-3 p-4">
			<Banner tone="warning" icon="alert-triangle">{error}</Banner>
			<Button label={ingredientText.historyRetry} icon="refresh" variant="tertiary" onclick={() => attempt++} />
		</div>
	{:else if !loading && total === 0}
		<Notice text={empty} />
	{:else}
		<DataTable
			{columns}
			rows={items}
			rowKey={(row) => row.id}
			{loading}
			{trailing}
			highlight={(row) => row.id === movement.id}
			onopen={(row) => (row.id === movement.id ? undefined : void goto(path(row.id)))}
		/>
		<div class="border-t border-slate-100 px-4 pb-4 tablet:px-5">
			<Pager {page} {total} unit="catatan" disabled={loading} onchange={(next) => (page = next)} />
		</div>
	{/if}
</Card>
