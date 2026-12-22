<script lang="ts" generics="Key extends string">
	import { goto } from '$app/navigation';
	import type { Snippet } from 'svelte';
	import Card from '$lib/components/card/Card.svelte';
	import { enter } from '$lib/motion/transitions';
	import Tabs from './Tabs.svelte';

	/** The sections of one record: tabs from tablet up; on a phone a list whose rows each open their own page, left with the page's back arrow. */
	let {
		sections,
		opened,
		label,
		href,
		children
	}: {
		sections: { key: Key; label: string; icon: string }[];
		/** The section named in the address; without one a phone shows the list and wider screens the first section. */
		opened: string | null;
		label: string;
		/** The address of a section, or of the list when no key is given. */
		href: (key?: Key) => string;
		children: Snippet<[Key]>;
	} = $props();

	const picked = $derived(sections.find((section) => section.key === opened));
	const current = $derived(picked ?? sections[0]);
	const tabs = $derived(sections.map(({ key, label }) => ({ key, label })));

	function pick(key: string): void {
		const next = sections.find((section) => section.key === key);
		if (next) void goto(href(next.key), { replaceState: true, noScroll: true, keepFocus: true });
	}
</script>

{#if current}
	{#if picked}
		<h2 class="text-base font-semibold text-brand-ink tablet:hidden">{picked.label}</h2>
	{:else}
		<nav aria-label={label} class="tablet:hidden">
			<Card flush>
				<ul class="divide-y divide-slate-100">
					{#each sections as section (section.key)}
						<li>
							<a
								href={href(section.key)}
								class="flex min-h-12 w-full items-center gap-3 px-4 py-3 hover:bg-brand-page focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-brand"
							>
								<i class="ti ti-{section.icon} shrink-0 text-lg text-brand" aria-hidden="true"></i>
								<span class="flex-1 text-sm font-semibold text-slate-800">{section.label}</span>
								<i class="ti ti-chevron-right shrink-0 text-slate-400" aria-hidden="true"></i>
							</a>
						</li>
					{/each}
				</ul>
			</Card>
		</nav>
	{/if}
	<div class="hidden tablet:block">
		<Tabs {tabs} {label} variant="pill" bind:value={() => current.key, pick} />
	</div>
	{#key current.key}
		<div class="{picked ? 'flex' : 'hidden tablet:flex'} flex-col gap-4 tablet:gap-6" in:enter>
			{@render children(current.key)}
		</div>
	{/key}
{/if}
