<script lang="ts">
	import { goto } from '$app/navigation';
	import Button from '$lib/components/button/Button.svelte';
	import MoreButton from '$lib/components/button/MoreButton.svelte';
	import { ingredientColumns } from '$lib/features/ingredients/columns';
	import IngredientsView from '$lib/features/ingredients/components/IngredientsView.svelte';
	import { IngredientsState } from '$lib/features/ingredients/ingredients.svelte';
	import ManageShell from '$lib/features/manage/ManageShell.svelte';
	import { ingredientNewPath } from '$lib/nav/pages';
	import { controlText } from '$lib/text/controls';
	import { pageText } from '$lib/text/pages';

	const ingredients = new IngredientsState(true);
</script>

<ManageShell manage={ingredients} filters={ingredients.filters} title={pageText.indirectTitle} description={pageText.indirectDescription} loadingText={pageText.loadingIndirect}>
	{#snippet actions()}
		<Button label={pageText.catalog} icon="books" compact onclick={() => void ingredients.openCatalog()} />
		<Button label={controlText.addIngredient} icon="plus" variant="primary" compact onclick={() => void goto(ingredientNewPath(true))} />
		<MoreButton selection={ingredients.selection} exporter={{ title: pageText.exportTitles.indirect, columns: ingredientColumns, rows: () => ingredients.exportRows() }} />
	{/snippet}
	{#snippet children()}
		<IngredientsView {ingredients} />
	{/snippet}
</ManageShell>
