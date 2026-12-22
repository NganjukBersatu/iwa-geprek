<script lang="ts">
	import { goto } from '$app/navigation';
	import { assignmentPath, personSchedulePath } from '$lib/nav/pages';
	import Card from '$lib/components/card/Card.svelte';
	import { noMatchText } from '$lib/components/filter/no-match';
	import Notice from '$lib/components/card/Notice.svelte';
	import MatrixTable, { type MatrixColumn } from '$lib/components/table/MatrixTable.svelte';
	import { dayInList, dayLabel, todayIso } from '$lib/date/range';
	import OvertimeMark from './OvertimeMark.svelte';
	import type { DayEdit } from '../day-edit.svelte';
	import type { ScheduleState } from '../schedule.svelte';
	import { dayTone } from '../day-tone';
	import AttendanceMark from './AttendanceMark.svelte';
	import ShiftCodeBadge from '$lib/components/card/ShiftCodeBadge.svelte';
	import { termText } from '$lib/text/terms';
	import { scheduleText } from '$lib/text/schedule';
	import { format } from '$lib/text/format';

	let { schedule, edit }: { schedule: ScheduleState; edit: DayEdit } = $props();

	const today = todayIso();
	const noMatch = $derived(noMatchText('karyawan', schedule.search !== '', schedule.filters.chosen('peran')));
	const columns = $derived<MatrixColumn[]>(
		schedule.dates.map((date) => {
			const label = dayLabel(date);
			return { key: date, label: `${label.weekday} ${dayInList(date, schedule.dates)}`, first: date === today, head: `min-w-24 text-center ${date === today ? 'bg-brand text-white' : ''}` };
		})
	);
</script>

<Card flush>
	{#if schedule.people.length === 0}
		<Notice text={noMatch ?? scheduleText.noScheduledEmployees} />
	{:else}
		<MatrixTable leadLabel="Karyawan" {columns} rows={schedule.people} rowKey={([userId]) => userId}>
			{#snippet lead([userId, username])}
				{#if schedule.range}<a href={personSchedulePath(userId, schedule.range)} class="font-semibold text-brand-ink hover:text-brand hover:underline">{username}</a>{/if}
			{/snippet}
			{#snippet cell([userId, username], column)}
				{@const date = column.key}
				{@const mine = schedule.itemsOn(date).filter((item) => item.user_id === userId)}
				{@const off = schedule.daysOffOn(date).find((item) => item.user_id === userId)}
				{@const leave = schedule.leaveOn(userId, date)}
				<span class="flex flex-col items-center gap-0.5">
					{#each mine as item (item.id)}
						<button type="button" onclick={() => (edit.mayEdit(userId) ? edit.open(userId, date) : void goto(assignmentPath(item.id)))} class="flex w-full flex-col items-center gap-0.5 rounded-lg px-1 py-0.5 hover:bg-brand-page" aria-label={format(scheduleText.scheduleOfPersonDate, { name: username, date: date })}>
							<ShiftCodeBadge code={schedule.codeOf(item.shift_code_id)} />
							<AttendanceMark record={schedule.attendanceFor(item)} {leave} missed={schedule.missed(item)} />
						</button>
					{/each}
					{#if mine.length === 0}<AttendanceMark {leave} />{/if}
					<OvertimeMark items={schedule.overtimeOn(userId, date)} />
					{#if off}
						{#if edit.mayEdit(userId)}
							<button type="button" class="flex min-h-8 w-full items-center justify-center rounded-lg text-xs hover:bg-brand-page" aria-label={format(scheduleText.assignPersonDate, { name: username, date: date })} onclick={() => edit.open(userId, date)}><span class="px-2 py-0.5 {dayTone.off}">{termText.dayOff}</span></button>
						{:else}
							<span class="px-2 py-0.5 text-xs {dayTone.off}">{termText.dayOff}</span>
						{/if}
					{:else if mine.length === 0 && edit.mayEdit(userId)}
						<button type="button" class="flex min-h-8 w-full items-center justify-center rounded-lg text-xs hover:bg-brand-page" aria-label={format(scheduleText.assignPersonDate, { name: username, date: date })} onclick={() => edit.open(userId, date)}><span class="px-3 py-0.5 {dayTone.empty}"><i class="ti ti-plus" aria-hidden="true"></i></span></button>
					{/if}
				</span>
			{/snippet}
		</MatrixTable>
	{/if}
</Card>
