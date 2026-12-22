<script lang="ts">
	import ButtonRow from '$lib/components/button/ButtonRow.svelte';
	import type { Snippet } from 'svelte';
	import { controlText } from '$lib/text/controls';
	import { format } from '$lib/text/format';
	import TitleBlock from './TitleBlock.svelte';
	import type { Back } from './types';

	/** The top of a page that has a trail: the trail to this page, then its title and one line of explanation, plain on the page, with the actions beside the title. */
	let {
		title,
		description,
		items,
		back,
		badge,
		actions
	}: {
		title: string;
		description?: string;
		items: { label: string; href?: string }[];
		/** Where the back arrow leads, when it is not the page above in the trail. */
		back?: Back;
		/** A status shown beside the title. */
		badge?: Snippet;
		actions?: Snippet;
	} = $props();

	/** Panah selalu menuju halaman tepat di atasnya; jejak hanya tampil di layar lebar. */
	const above = $derived(items.slice(0, -1).findLast((item) => item.href));
	const parent = $derived(back ?? (above ? { label: format(controlText.backTo, { page: above.label }), href: above.href } : undefined));
</script>

<svelte:head><title>{format(controlText.pageTitleWithBrand, { title: title })}</title></svelte:head>

<header class="flex flex-col gap-4">
	<nav aria-label={controlText.breadcrumb} class="max-tablet:hidden">
		<ol class="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
			{#each items as item, index (index)}
				{@const last = index === items.length - 1}
				<li class="flex min-w-0 items-center gap-2">
					{#if index > 0}<i class="ti ti-chevron-right text-slate-400" aria-hidden="true"></i>{/if}
					{#if last}
						<span aria-current="page" class="truncate font-semibold text-brand-ink">{item.label}</span>
					{:else if item.href}
						<a href={item.href} class="truncate font-semibold text-slate-500 hover:text-brand hover:underline">{item.label}</a>
					{:else}
						<span class="truncate font-semibold text-slate-500">{item.label}</span>
					{/if}
				</li>
			{/each}
		</ol>
	</nav>
	<div class="flex flex-col gap-3 laptop:flex-row laptop:items-start laptop:justify-between">
		<TitleBlock {title} {description} back={parent} {badge} />
		{#if actions}
			<ButtonRow class="laptop:shrink-0 laptop:flex-nowrap">{@render actions()}</ButtonRow>
		{/if}
	</div>
</header>
