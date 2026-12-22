<script lang="ts">
	import type { Snippet } from 'svelte';
	import BackButton from '$lib/components/button/BackButton.svelte';
	import type { Back } from './types';

	/** Judul setiap halaman: panah kembali selalu sebaris dengan baris pertama judul, dan keterangan di bawahnya. */
	let {
		title,
		description,
		back,
		badge
	}: {
		title: string;
		description?: string;
		back?: Back;
		badge?: Snippet;
	} = $props();
</script>

<div class="min-w-0">
	<div class="flex items-start">
		{#if back}<BackButton {...back} />{/if}
		<div class="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1 {back ? 'py-2 pointer-fine:py-0' : ''}">
			<h1 class="text-xl font-semibold text-brand-ink wrap-break-word">{title}</h1>
			{#if badge}{@render badge()}{/if}
		</div>
	</div>
	{#if description}
		<p class="max-w-3xl text-xs leading-5 text-slate-500 {back ? 'pointer-fine:mt-0.5' : 'mt-0.5'}">{description}</p>
	{/if}
</div>
