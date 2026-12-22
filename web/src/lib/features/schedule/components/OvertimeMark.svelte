<script lang="ts">
	import type { DayOvertime } from '$lib/api/types';
	import { tones } from '$lib/components/card/tone';
	import { formatClockRange, formatTime } from '$lib/format/datetime';
	import { format } from '$lib/text/format';
	import { scheduleText } from '$lib/text/schedule';

	/** The overtime recorded for one person on one day; an icon where the column is as narrow as a phone's. */
	let { items, dense = false }: { items: DayOvertime[]; dense?: boolean } = $props();
</script>

{#each items as item (item.id)}
	{@const label = format(scheduleText.overtimeMark, { hours: formatClockRange(formatTime(item.started_at), item.ended_at ? formatTime(item.ended_at) : null) })}
	<span class="whitespace-nowrap rounded-md border px-1 text-xs font-semibold {tones.warning.pill}" title={label}>{#if dense}<i class="ti ti-clock-plus" aria-hidden="true"></i><span class="sr-only">{label}</span>{:else}{label}{/if}</span>
{/each}
