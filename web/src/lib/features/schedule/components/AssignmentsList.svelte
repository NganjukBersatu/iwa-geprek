<script lang="ts">
	import { goto } from '$app/navigation';
	import { assignmentPath } from '$lib/nav/pages';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import Pager from '$lib/components/pager/Pager.svelte';
	import { pageOf } from '$lib/components/pager/page-of';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import { assignmentColumns, type DayRow } from '../columns';
	import type { DayEdit } from '../day-edit.svelte';
	import { dayTone } from '../day-tone';
	import type { ScheduleState } from '../schedule.svelte';
	import AttendanceMark from './AttendanceMark.svelte';
	import OvertimeMark from './OvertimeMark.svelte';
	import ShiftCodeBadge from '$lib/components/card/ShiftCodeBadge.svelte';
	import { termText } from '$lib/text/terms';
	import { scheduleText } from '$lib/text/schedule';

	let { schedule, edit }: { schedule: ScheduleState; edit: DayEdit } = $props();

	const collator = new Intl.Collator('id');
	const columns = $derived(assignmentColumns(schedule.codeOf));

	/** The same days as the table and the board hold, ordered here because empty days exist only on screen. */
	const rows = $derived.by((): DayRow[] => {
		const found = schedule.dates.flatMap((date): DayRow[] => [
			...schedule.itemsOn(date).map((item) => ({ id: item.id, userId: item.user_id, name: schedule.nameOf(item.user_id, item.user_username), date, item })),
			...schedule.daysOffOn(date).map((off) => ({ id: off.id, userId: off.user_id, name: schedule.nameOf(off.user_id, off.user_username), date, off })),
			...schedule.leavesAloneOn(date).map((leave) => ({ id: `${leave.id}|${date}`, userId: leave.user_id, name: schedule.nameOf(leave.user_id, leave.user_username), date })),
			...schedule.unsetOn(date).map((person) => ({ id: `${person.id}|${date}`, userId: person.id, name: person.name || person.username, date }))
		]);
		const order = schedule.sort.order;
		const byDay = (a: DayRow, b: DayRow) => collator.compare(a.date, b.date) || collator.compare(a.name, b.name);
		const column = order.kind === 'column' ? columns.find((item) => item.sort === order.key) : undefined;
		if (order.kind === 'default' || !column) return found.sort(byDay);
		const text = (row: DayRow) => (column.sort === 'date' ? row.date : column.value(row));
		const direction = order.descending ? -1 : 1;
		return found.sort((a, b) => direction * collator.compare(text(a), text(b)) || byDay(a, b));
	});
	const shown = $derived(pageOf(rows, schedule.page));

	/** The same sheet as the table and the board; anyone who may not arrange reads the shift. */
	function open(row: DayRow): void {
		if (edit.mayEdit(row.userId)) edit.open(row.userId, row.date);
		else if (row.item) void goto(assignmentPath(row.item.id));
	}
</script>

<Card flush>
	<CardHeader divided title={scheduleText.listTitle} description={scheduleText.listDescription} />
	{#if rows.length === 0}
		<Notice text={scheduleText.noAssignments} />
	{:else}
		<!-- Selama memilih baris, ketukan dipakai kotak centangnya. -->
		<DataTable
			sort={schedule.sort}
			{columns}
			rows={shown.rows}
			rowKey={(row) => row.id}
			loading={schedule.loading}
			selection={schedule.canArrange ? schedule.selection : undefined}
			selectable={(row) => row.item !== undefined}
			onopen={schedule.selection.enabled ? undefined : open}
		>
			{#snippet cell(row, column)}
				{#if column.key === 'kode'}
					<span class="flex flex-wrap items-center gap-1">
						{#if row.item}
							<ShiftCodeBadge code={schedule.codeOf(row.item.shift_code_id)} showTime />
							<OvertimeMark items={schedule.overtimeOn(row.userId, row.date)} />
						{:else if row.off}
							<span class="px-2 py-0.5 {dayTone.off}">{termText.dayOff}</span>
						{:else if !schedule.leaveOn(row.userId, row.date)}
							<span class="px-2 py-0.5 {dayTone.empty}">{scheduleText.notSet}</span>
						{/if}
					</span>
				{:else if column.key === 'kehadiran'}
					<AttendanceMark record={row.item && schedule.attendanceFor(row.item)} leave={schedule.leaveOn(row.userId, row.date)} missed={row.item !== undefined && schedule.missed(row.item)} />
				{:else}
					{column.value(row)}
				{/if}
			{/snippet}
		</DataTable>
		<div class="border-t border-slate-100 px-4 pb-4 tablet:px-5">
			<Pager page={shown.page} total={rows.length} unit="jadwal" disabled={schedule.loading} onchange={(next) => (schedule.page = next)} />
		</div>
	{/if}
</Card>
