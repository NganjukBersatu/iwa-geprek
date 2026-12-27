<script lang="ts">
	import IconButton from '../button/IconButton.svelte';
	import { formatWeekdayDate, shiftDays, todayIso } from '$lib/date/range';
	import type { Filters } from './filters.svelte';

	/** Panah pindah hari untuk filter tanggal; hanya tampil selama rentangnya satu hari. */
	let { filters, key, previousLabel, nextLabel }: { filters: Filters; key: string; previousLabel: string; nextLabel: string } = $props();

	const range = $derived(filters.range(key));
	const day = $derived(range && range.from === range.to ? range.from : null);

	function step(from: string, days: number): void {
		const target = shiftDays(from, days);
		filters.set(key, target === todayIso() ? { preset: 'today' } : { from: target, to: target });
	}
</script>

{#if day}
	<div class="flex items-center justify-between gap-3 tablet:justify-start">
		<IconButton icon="chevron-left" label={previousLabel} onclick={() => step(day, -1)} />
		<span class="min-w-48 text-center font-semibold text-slate-800" aria-live="polite">{formatWeekdayDate(day)}</span>
		<IconButton icon="chevron-right" label={nextLabel} disabled={day >= todayIso()} onclick={() => step(day, 1)} />
	</div>
{/if}
