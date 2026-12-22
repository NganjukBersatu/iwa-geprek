<script lang="ts">
	import Button from '$lib/components/button/Button.svelte';
	import DateRangePanel from '$lib/components/filter/DateRangePanel.svelte';
	import PickerField from '$lib/components/form/PickerField.svelte';
	import { datesIn, formatDate, formatDayMonth, formatRange, neighbourRange, presetRange, todayIso, WEEK_PRESETS, type DateRange } from '$lib/date/range';
	import { format } from '$lib/text/format';
	import { scheduleText } from '$lib/text/schedule';

	/** The one way to pick schedule dates: any start, any end, any length. */
	let { label, range, required = false, error, steps = false, onselect }: { label: string; range: DateRange | null; required?: boolean; error?: string; /** Arrows that move to the dates right before and after. */ steps?: boolean; onselect: (range: DateRange) => void } = $props();

	let open = $state(false);
	function pick(next: DateRange): void {
		open = false;
		onselect(next);
	}

	/** The year is only written for another year. */
	const short = (iso: string): string => (iso.slice(0, 4) === todayIso().slice(0, 4) ? formatDayMonth(iso) : formatDate(iso));

	/** Shorter next to the arrows, where a phone has little room left. */
	const summary = $derived(
		!range
			? scheduleText.chooseRange
			: steps
				? range.from === range.to
					? short(range.from)
					: format(scheduleText.daySpan, { from: short(range.from), to: short(range.to) })
				: format(scheduleText.rangeDays, { range: formatRange(range), count: datesIn(range).length })
	);
</script>

{#snippet field()}
	<PickerField {label} {summary} chosen={range !== null} bind:open {required} hint={open ? scheduleText.rangeHint : undefined} {error}>
		{#if steps}
			<div class="flex flex-wrap gap-2">
				{#each WEEK_PRESETS as preset (preset.value)}
					<Button label={preset.label} small onclick={() => pick(presetRange(preset.value)!)} />
				{/each}
			</div>
		{/if}
		<DateRangePanel
			value={range}
			reach="future"
			onselect={pick}
		/>
	</PickerField>
{/snippet}

{#if steps && range}
	<!-- Panah sejajar kotaknya, dan hilang saat kalender terbuka supaya kalendernya mendapat lebar penuh. -->
	<div class="flex items-start gap-1 tablet:gap-2">
		{#if !open}<Button class="mt-5 max-tablet:size-11!" label={scheduleText.earlierDates} icon="chevron-left" iconOnly onclick={() => onselect(neighbourRange(range, -1))} />{/if}
		<div class="min-w-0 flex-1">{@render field()}</div>
		{#if !open}<Button class="mt-5 max-tablet:size-11!" label={scheduleText.laterDates} icon="chevron-right" iconOnly onclick={() => onselect(neighbourRange(range, 1))} />{/if}
	</div>
{:else}
	{@render field()}
{/if}
