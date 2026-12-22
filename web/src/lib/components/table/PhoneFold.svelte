<script lang="ts">
	import type { Snippet } from 'svelte';
	import { controlText } from '$lib/text/controls';
	import { format } from '$lib/text/format';

	/** A long list that starts short on a phone: `children` gets the class of each row by its index, and a button under the list shows the rest. From tablet up every row shows. */
	let { count, limit = 5, children }: { count: number; limit?: number | undefined; children: Snippet<[(index: number) => string]> } = $props();

	let open = $state(false);
	const rowClass = $derived((index: number) => (!open && index >= limit ? 'max-tablet:hidden' : ''));
</script>

{@render children(rowClass)}
{#if count > limit}
	<button type="button" aria-expanded={open} onclick={() => (open = !open)} class="flex w-full items-center justify-center gap-1 py-3 text-xs font-semibold text-brand tablet:hidden">
		{open ? controlText.showLess : format(controlText.showMoreCount, { count: count - limit })}
		<i class="ti ti-chevron-down text-sm {open ? 'rotate-180' : ''}" aria-hidden="true"></i>
	</button>
{/if}
