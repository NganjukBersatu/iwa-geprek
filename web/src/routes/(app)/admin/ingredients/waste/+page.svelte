<script lang="ts">
	import { goto } from '$app/navigation';
	import { lossBulkPath, lossNewPath } from '$lib/nav/pages';
	import MenuButton from '$lib/components/button/MenuButton.svelte';
	import { controlText } from '$lib/text/controls';
	import { ingredientLossText } from '$lib/text/ingredient-losses';
	import MoreButton from '$lib/components/button/MoreButton.svelte';
	import LossesView from '$lib/features/ingredient-losses/components/LossesView.svelte';
	import { IngredientLossesState } from '$lib/features/ingredient-losses/ingredient-losses.svelte';
	import { TRIAL, WASTE } from '$lib/features/ingredient-losses/kinds';
	import { lossColumns } from '$lib/features/ingredient-losses/columns';
	import ManageShell from '$lib/features/manage/ManageShell.svelte';
	import { pageText } from '$lib/text/pages';

	const losses = new IngredientLossesState();
</script>

<ManageShell
	manage={losses}
	filters={losses.filters}
	title={pageText.lossesTitle}
	description={pageText.lossesDescription}
	loadingText={pageText.loadingLosses}
>
	{#snippet actions()}
		<!-- Jenis dipilih di menu, bukan dari filter daftar, supaya RnD bisa dicatat satu per satu. -->
		<MenuButton
			label={pageText.record}
			icon="plus"
			variant="primary"
			compact
			items={[
				{ label: ingredientLossText.damagedOne, icon: 'trash', description: controlText.addOneHint, onclick: () => void goto(lossNewPath(WASTE)) },
				{ label: ingredientLossText.rndOne, icon: 'flask', description: controlText.addOneHint, onclick: () => void goto(lossNewPath(TRIAL)) },
				{ label: controlText.addMany, icon: 'list-details', description: ingredientLossText.manyHint, onclick: () => void goto(lossBulkPath()) }
			]}
		/>
		<MoreButton exporter={{ title: losses.kind === WASTE ? pageText.exportTitles.waste : pageText.exportTitles.rnd, columns: lossColumns(losses.kind), rows: () => losses.exportRows() }} />
	{/snippet}
	{#snippet children()}
		<LossesView {losses} />
	{/snippet}
</ManageShell>
