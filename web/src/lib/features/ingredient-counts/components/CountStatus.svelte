<script lang="ts">
	import Badge from '$lib/components/card/Badge.svelte';
	import { termText } from '$lib/text/terms';
	import { ingredientCountText } from '$lib/text/ingredient-counts';

	/** Status satu bahan di lembar opname: belum dihitung, sistem minus, cocok, terpakai (bahan tidak langsung), atau selisih. */
	let { difference, closing, indirect = false }: { difference: number | null; closing: string; indirect?: boolean } = $props();
</script>

{#if difference === null}
	<Badge tone="neutral">{ingredientCountText.notCounted}</Badge>
{:else if Number(closing) < 0}
	<Badge tone="danger">{ingredientCountText.systemMinus}</Badge>
{:else if difference === 0}
	<Badge tone="success">{ingredientCountText.match}</Badge>
{:else if indirect && difference < 0}
	<Badge tone="info">{termText.usedStock}</Badge>
{:else}
	<Badge tone="warning">{termText.difference}</Badge>
{/if}
