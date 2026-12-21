<script lang="ts">
	import Button from '$lib/components/button/Button.svelte';
	import type { IngredientCountsState } from '../ingredient-counts.svelte';
	import { ingredientCountText } from '$lib/text/ingredient-counts';

	/** Tombol Ubah di kepala halaman, di sebelah kiri Filter: membuka kolom jumlah fisik di lembar opname. */
	let { counts }: { counts: IngredientCountsState } = $props();
</script>

{#if counts.canCount && (counts.sheet?.rows.length ?? 0) > 0}
	<Button label={ingredientCountText.edit} icon="pencil" onclick={() => counts.startEditing()} />
{/if}
