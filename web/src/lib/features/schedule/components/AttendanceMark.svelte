<script lang="ts">
	import type { AttendanceRecord, ScheduledLeave } from '$lib/api/types';
	import Badge from '$lib/components/card/Badge.svelte';
	import { tones } from '$lib/components/card/tone';
	import { formatTime } from '$lib/format/datetime';
	import { STATUS_LABELS, STATUS_TONES } from '../../attendance-list/labels';
	import { scheduleText } from '$lib/text/schedule';
	import { format } from '$lib/text/format';

	/** The attendance record of a shift; without one, the approved leave of that day, or Alfa once the shift has passed. */
	let { record, leave, missed = false, dense = false }: { record?: AttendanceRecord; leave?: ScheduledLeave; missed?: boolean; dense?: boolean } = $props();

	const status = $derived(record?.status ?? leave?.type ?? (missed ? 'alfa' : null));
</script>

{#if dense}
	{#if status}<span class="rounded-md border px-0.5 text-xs font-semibold {tones[STATUS_TONES[status]].pill}">{STATUS_LABELS[status]}</span>{/if}
{:else if record}
	<Badge tone={STATUS_TONES[record.status]} title={record.clock_in_at ? format(scheduleText.clockedInAt, { time: formatTime(record.clock_in_at), leaving: record.clock_out_at ? `, pulang ${formatTime(record.clock_out_at)}` : ', belum pulang' }) : undefined}>
		{STATUS_LABELS[record.status]}{#if record.clock_in_at}<span class="font-normal"> {formatTime(record.clock_in_at)}</span>{/if}
	</Badge>
{:else if status}
	<Badge tone={STATUS_TONES[status]}>{STATUS_LABELS[status]}</Badge>
{/if}
