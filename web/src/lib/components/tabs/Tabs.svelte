<script lang="ts">
	import ButtonRow from '$lib/components/button/ButtonRow.svelte';
	import { dynamicStyle } from '$lib/motion/actions';
	import type { Snippet } from 'svelte';

	type Tab = { key: string; label: string; count?: number; icon?: string };

	let {
		tabs,
		value = $bindable(''),
		label,
		variant = 'line',
		actions,
		class: className = ''
	}: {
		tabs: Tab[];
		value?: string;
		label: string;
		/** `line` is the underlined bar above a panel, `pill` the row of rounded buttons used on open pages. */
		variant?: 'line' | 'pill';
		actions?: Snippet;
		class?: string;
	} = $props();

	const SCROLL_ROW = 'overflow-x-auto [scrollbar-width:none]! [&::-webkit-scrollbar]:hidden!';
	const MORE_FADE = '[mask-image:linear-gradient(to_right,black_calc(100%-2.5rem),transparent)]';

	let row = $state<HTMLElement>();
	let rowWidth = $state(0);
	let tabsWidth = $state(0);
	let hasMore = $state(false);
	let mark = $state({ left: 0, width: 0 });

	function checkMore(): void {
		if (row) hasMore = row.scrollWidth - row.clientWidth - row.scrollLeft > 1;
	}

	// Hanya baris tab yang digeser, supaya halaman tidak ikut bergulir.
	$effect(() => {
		void value;
		void rowWidth;
		void tabsWidth;
		void tabs;
		const picked = row?.querySelector<HTMLElement>('[aria-selected="true"]');
		if (!row || !picked) return;
		mark = { left: picked.offsetLeft, width: picked.offsetWidth };
		const box = row.getBoundingClientRect();
		const tab = picked.getBoundingClientRect();
		row.scrollLeft += tab.left - box.left - (box.width - tab.width) / 2;
		checkMore();
	});
</script>

{#if variant === 'pill'}
	<div bind:this={row} bind:clientWidth={rowWidth} onscroll={checkMore} role="tablist" aria-label={label} class="{SCROLL_ROW} {hasMore ? MORE_FADE : ''} flex gap-2 py-1 tablet:flex-wrap {className}">
		{#each tabs as tab (tab.key)}
			<button
				type="button"
				role="tab"
				aria-selected={tab.key === value}
				onclick={() => (value = tab.key)}
				class="inline-flex shrink-0 items-center gap-2 whitespace-nowrap rounded-full border border-brand-line px-4 py-2 text-sm font-semibold transition hover:-translate-y-0.5 motion-reduce:transition-none {tab.key === value ? 'border-2 border-brand bg-brand text-brand-on' : 'bg-white text-brand-deep'}"
			>
				{#if tab.icon}<i class="ti ti-{tab.icon}" aria-hidden="true"></i>{/if}
				{tab.label}
			</button>
		{/each}
	</div>
{:else}
	<div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 tablet:px-3 {className}">
		<div bind:this={row} bind:clientWidth={rowWidth} onscroll={checkMore} class="{SCROLL_ROW} {hasMore ? MORE_FADE : ''} max-w-full max-tablet:w-full">
			<div bind:clientWidth={tabsWidth} role="tablist" aria-label={label} class="relative inline-grid w-max max-tablet:min-w-full grid-flow-col auto-cols-auto tablet:auto-cols-fr">
				{#each tabs as tab (tab.key)}
					<button
						type="button"
						role="tab"
						aria-selected={tab.key === value}
						onclick={() => (value = tab.key)}
						class="flex min-h-12 items-center justify-center gap-1.5 whitespace-nowrap px-2 text-sm tablet:gap-2 tablet:px-4 tablet:min-w-[11rem] transition-colors motion-reduce:transition-none {tab.key === value ? 'font-semibold text-brand' : 'font-semibold text-slate-500 hover:text-brand'}"
					>
						{tab.label}
						{#if tab.count !== undefined}
							<span class="rounded-full px-2 text-xs transition-colors motion-reduce:transition-none {tab.key === value ? 'bg-brand text-white' : 'bg-slate-100 text-slate-500'}">{tab.count}</span>
						{/if}
					</button>
				{/each}
				<span
					aria-hidden="true"
					class="absolute bottom-0 left-0 h-0.5 rounded-t bg-brand transition-[transform,width] duration-300 ease-out motion-reduce:transition-none"
					use:dynamicStyle={{ width: `${mark.width}px`, transform: `translateX(${mark.left}px)` }}
				></span>
			</div>
		</div>
		{#if actions}
			<ButtonRow class="py-1">{@render actions()}</ButtonRow>
		{/if}
	</div>
{/if}
