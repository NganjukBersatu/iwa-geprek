<script lang="ts">
	import ButtonRow from '$lib/components/button/ButtonRow.svelte';
	import type { Snippet } from 'svelte';
	import { controlText } from '$lib/text/controls';
	import { format } from '$lib/text/format';
	import TitleBlock from './TitleBlock.svelte';
	import type { Back } from './types';

	let {
		title,
		description,
		back,
		actions,
		class: className = ''
	}: {
		title: string;
		description?: string;
		back?: Back;
		actions?: Snippet;
		class?: string;
	} = $props();
</script>

<svelte:head><title>{format(controlText.pageTitleWithBrand, { title: title })}</title></svelte:head>

<header class="flex flex-col gap-3 laptop:flex-row laptop:items-center laptop:justify-between {className}">
	<TitleBlock {title} {description} {back} />

	{#if actions}
		<ButtonRow class="laptop:shrink-0 laptop:flex-nowrap">{@render actions()}</ButtonRow>
	{/if}
</header>
