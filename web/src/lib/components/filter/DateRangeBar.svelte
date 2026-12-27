<script lang="ts">
	import { Popover, Portal } from '@skeletonlabs/skeleton-svelte';
	import Button from '../button/Button.svelte';
	import { controlSize, secondaryStyle, selectedStyle } from '../button/button-style';
	import DateRangePanel from './DateRangePanel.svelte';
	import { DATE_PRESETS, formatRange, presetRange, type DateRange } from '$lib/date/range';
	import { controlText } from '$lib/text/controls';
	import { format } from '$lib/text/format';
	import type { Filters } from './filters.svelte';

	/** Baris rentang tanggal yang selalu terlihat, memakai filter tanggal yang sama dengan tombol Filter. */
	let {
		filters,
		key = 'rentang',
		fallback = null
	}: {
		filters: Filters;
		key?: string;
		/** Pilihan yang ditandai selama belum ada yang dipilih, sesuai rentang bawaan halaman. */
		fallback?: string | null;
	} = $props();

	let open = $state(false);

	const def = $derived(filters.defs.find((item) => item.key === key));
	const picked = $derived(filters.pick(key));
	const custom = $derived(!!picked && typeof picked === 'object' && 'from' in picked);
	const active = $derived(picked && typeof picked === 'object' && 'preset' in picked ? picked.preset : picked ? null : fallback);
	const shown = $derived(filters.range(key) ?? (fallback ? presetRange(fallback) : null));

	function choose(range: DateRange): void {
		filters.set(key, range);
		open = false;
	}
</script>

{#if def?.kind === 'date'}
	<section class="flex flex-col gap-2" aria-label={controlText.dateRange}>
		<div class="flex flex-wrap gap-2">
			{#each def.presets ?? DATE_PRESETS as preset (preset.value)}
				<Button label={preset.label} active={active === preset.value} onclick={() => filters.set(key, { preset: preset.value })} />
			{/each}
			<Popover {open} onOpenChange={(details) => (open = details.open)} positioning={{ placement: 'bottom-start' }}>
				<Popover.Trigger class="btn btn-sm shrink-0 font-semibold hover:brightness-100 {controlSize} {custom ? selectedStyle : secondaryStyle}">
					<i class="ti ti-{custom ? 'check' : 'calendar'} text-sm" aria-hidden="true"></i>
					<span>{controlText.chooseDate}</span>
				</Popover.Trigger>
				<Portal>
					<Popover.Positioner>
						<Popover.Content class="z-50 outline-none">
							<div class="max-h-[80dvh] w-80 max-w-[calc(100vw-2rem)] overflow-y-auto rounded-lg border border-slate-100 bg-white p-2 shadow-xl">
								<!-- Panel hanya membaca nilai saat dipasang, jadi dipasang ulang setiap kali popover dibuka. -->
								{#if open}
									<DateRangePanel value={filters.range(key)} reach={def.reach} onselect={choose} />
								{/if}
							</div>
						</Popover.Content>
					</Popover.Positioner>
				</Portal>
			</Popover>
		</div>
		{#if shown}
			<p class="text-sm text-slate-500" aria-live="polite">{format(controlText.periodShown, { range: formatRange(shown) })}</p>
		{/if}
	</section>
{/if}
