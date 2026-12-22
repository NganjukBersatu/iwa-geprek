<script lang="ts">
	import { MediaQuery } from 'svelte/reactivity';
	import { goto } from '$app/navigation';
	import { assignmentPath } from '$lib/nav/pages';
	import { assignableRoles } from '$lib/features/roles/assignable';
	import { formatClockRange } from '$lib/format/datetime';
	import Button from '$lib/components/button/Button.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import SearchBox from '$lib/components/filter/SearchBox.svelte';
	import BulkActions from '$lib/components/table/BulkActions.svelte';
	import ConfirmDialog from '$lib/components/dialog/ConfirmDialog.svelte';
	import type { Assignment, ShiftCode } from '$lib/api/types';
	import type { Field } from '$lib/components/form/types';
	import { formatDate, todayIso } from '$lib/date/range';
	import { Drag, type DragItem, type DropTarget } from '../drag.svelte';
	import type { DayEdit } from '../day-edit.svelte';
	import type { ScheduleState } from '../schedule.svelte';
	import AssignmentsList from './AssignmentsList.svelte';
	import ShiftCodeBadge from '$lib/components/card/ShiftCodeBadge.svelte';
	import DayEditDialog from './DayEditDialog.svelte';
	import DragGhost from './DragGhost.svelte';
	import ScheduleBoard from './ScheduleBoard.svelte';
	import ScheduleGrid from './ScheduleGrid.svelte';
	import SchedulePeople from './SchedulePeople.svelte';
	import ScheduleRangeField from './ScheduleRangeField.svelte';
	import { RANGE_FILTER } from '../params';
	import { termText } from '$lib/text/terms';
	import { scheduleText } from '$lib/text/schedule';
	import RichText from '$lib/components/text/RichText.svelte';
	import { format } from '$lib/text/format';

	let { schedule, edit }: { schedule: ScheduleState; edit: DayEdit } = $props();

	const NAMES_SHOWN = 3;
	const nameOf = (item: { user_id: string; user_username: string } | null): string => (item ? schedule.nameOf(item.user_id, item.user_username) : '');

	/** Below the tablet breakpoint of styles/breakpoints.css. */
	const phone = new MediaQuery('width < 40rem');

	const drag = new Drag(
		(item: DragItem, target: DropTarget) => {
			if (item.kind === 'pool') {
				const date = target.kind === 'date' ? target.date : target.kind === 'assignment' ? target.date : null;
				if (date && edit.mayEdit(item.userId)) edit.open(item.userId, date);
				return;
			}
			const moved = schedule.items.find((entry) => entry.id === item.id);
			if (!moved) return;
			if (target.kind === 'date') schedule.askMove(moved, target.date);
			else if (target.kind === 'pool') schedule.askRelease(moved);
			else if (target.kind === 'assignment') {
				const other = schedule.items.find((entry) => entry.id === target.id);
				if (other && other.id !== moved.id) schedule.askSwap(moved, other);
			}
		},
		(item: DragItem) => {
			const tapped = item.kind === 'assignment' ? schedule.items.find((row) => row.id === item.id) : undefined;
			if (tapped) openItem(tapped);
		}
	);

	/** The day's sheet for whoever arranges; anyone else reads the assignment. */
	function openItem(item: Assignment): void {
		if (edit.mayEdit(item.user_id)) edit.open(item.user_id, item.date);
		else void goto(assignmentPath(item.id));
	}

	/** What a code means, written only from what it has: no hours and no category means nothing to add. */
	const note = (code: ShiftCode) => [code.is_day_off ? termText.dayOff : formatClockRange(code.start_clock, code.end_clock), code.category].filter(Boolean).join(' · ');
	const codeOptions = $derived(schedule.workCodes.map((code) => ({ value: code.id, label: code.code })));
	const roleOptions = $derived(assignableRoles(schedule.roles).map((role) => ({ value: role.id, label: role.name })));
	const changeFields = $derived<Field[]>([
		{ key: 'shift_code_id', label: scheduleText.shiftCode, kind: 'select', options: codeOptions },
		{ key: 'role_id', label: scheduleText.dayRole, kind: 'select', options: roleOptions },
		{ key: 'date', label: scheduleText.jumpToDate, kind: 'date' },
		{ key: 'note', label: termText.note }
	]);
</script>

{#snippet legend()}
	{#if schedule.usedCodes.length > 0}
		<details class="group rounded-xl border border-slate-100 bg-white p-4">
			<summary class="flex cursor-pointer list-none items-center justify-between gap-2 text-sm font-semibold text-slate-800">
				{format(scheduleText.codeLegend, { count: schedule.usedCodes.length })}
				<i class="ti ti-chevron-down text-slate-400 transition-transform group-open:rotate-180" aria-hidden="true"></i>
			</summary>
			<div class="mt-3 flex flex-col gap-4">
				{#each schedule.legend as group (group.outletId)}
					<section>
						<h4 class="text-xs font-semibold text-slate-500">{group.name}</h4>
						<ul class="mt-2 grid gap-2 tablet:grid-cols-2 laptop:grid-cols-3">
							{#each group.codes as code (code.id)}
								<li class="flex items-center gap-2 text-xs text-slate-500">
									<ShiftCodeBadge {code} />
									{#if note(code)}<span class="text-slate-600">{note(code)}</span>{/if}
								</li>
							{/each}
						</ul>
					</section>
				{/each}
			</div>
		</details>
	{/if}
{/snippet}

<div class="flex flex-col gap-4">
	<Card>
		<div class="flex flex-wrap items-start gap-3">
			<div class="w-full tablet:w-96">
				<ScheduleRangeField steps label={scheduleText.shownDates} range={schedule.range} onselect={(next) => schedule.filters.set(RANGE_FILTER, next)} />
			</div>
			<div class="flex w-full flex-col gap-1 tablet:w-72">
				<span class="text-xs font-semibold text-slate-600" aria-hidden="true">{termText.employee}</span>
				<SearchBox value={schedule.search} label={scheduleText.searchEmployee} placeholder={scheduleText.searchEmployee} onsearch={(query) => schedule.setSearch(query.trim())} />
			</div>
			<div class="hidden items-center gap-2 tablet:ml-auto tablet:flex">
				<Button label={scheduleText.tableView} icon="table" active={schedule.view === 'grid'} onclick={() => schedule.setView('grid')} />
				<Button label={scheduleText.boardView} icon="layout-kanban" active={schedule.view === 'board'} onclick={() => schedule.setView('board')} />
				<Button label={scheduleText.listView} icon="list-check" active={schedule.view === 'list'} onclick={() => schedule.setView('list')} />
			</div>
		</div>
	</Card>

	{#if schedule.attendanceFailed}
		<Banner tone="warning" icon="alert-triangle" title={scheduleText.attendanceLoadFailedTitle}>{scheduleText.attendanceLoadFailedHint}</Banner>
	{/if}

	{#if schedule.unscheduled.length > 0 && schedule.range && schedule.range.to >= todayIso()}
		{@const names = schedule.unscheduled.map((person) => person.name || person.username)}
		<Banner tone="warning" icon="user-exclamation" title={format(scheduleText.unscheduledTitle, { count: names.length })}>
			{names.length > NAMES_SHOWN ? format(scheduleText.namesAndMore, { names: names.slice(0, NAMES_SHOWN).join(', '), count: names.length - NAMES_SHOWN }) : names.join(', ')}
			{#snippet action()}<Button label={scheduleText.arrangeNow} onclick={() => edit.arrange(schedule.unscheduled.map((person) => person.id))} />{/snippet}
		</Banner>
	{/if}

	{#if phone.current}
		<SchedulePeople {schedule} {edit} />
	{:else if schedule.view === 'board'}
		<ScheduleBoard {schedule} {edit} {drag} onopen={openItem} />
	{:else if schedule.view === 'list'}
		<AssignmentsList {schedule} {edit} />
	{:else}
		<ScheduleGrid {schedule} {edit} />
	{/if}

	{#if !phone.current}
		{@render legend()}
	{/if}
</div>

<DragGhost {drag} />
<DayEditDialog {edit} />

{#if schedule.dropping}
	{@const drop = schedule.dropping}
	<ConfirmDialog open title={drop.kind === 'move' ? scheduleText.moveTitle : scheduleText.swapTitle} confirmLabel={drop.kind === 'move' ? scheduleText.moveConfirm : scheduleText.swapConfirm} onconfirm={() => void schedule.confirmDrop()} oncancel={() => (schedule.dropping = null)}>
		{#if drop.kind === 'move'}
			<RichText template={schedule.isOff(drop.item.user_id, drop.date) ? scheduleText.moveOverDayOffNote : scheduleText.moveNote} values={{ name: nameOf(drop.item), from: formatDate(drop.item.date), to: formatDate(drop.date) }} />
		{:else}
			<RichText template={scheduleText.swapNote} values={{ first: nameOf(drop.first), firstDate: formatDate(drop.first.date), second: nameOf(drop.second), secondDate: formatDate(drop.second.date) }} />
			{#each [[drop.first, drop.second], [drop.second, drop.first]] as const as [from, to] (from.id)}
				{#if schedule.isOff(from.user_id, to.date)}<span class="mt-1 block"><RichText template={scheduleText.swapDayOffNote} values={{ name: nameOf(from), from: formatDate(from.date), to: formatDate(to.date) }} /></span>{/if}
			{/each}
		{/if}
	</ConfirmDialog>
{/if}

<ConfirmDialog open={schedule.releasing !== null} title={scheduleText.unassignTitle} confirmLabel="Lepas" danger busy={schedule.working} onconfirm={() => void schedule.confirmRelease()} oncancel={() => (schedule.releasing = null)}>
	<RichText template={scheduleText.unassignNote} values={{ name: nameOf(schedule.releasing), date: schedule.releasing ? formatDate(schedule.releasing.date) : '' }} />
</ConfirmDialog>

{#if schedule.canArrange}
	<BulkActions
		selection={schedule.selection}
		noun="jadwal"
		bind:removing={schedule.bulkRemoveOpen}
		bind:changing={schedule.changeOpen}
		fields={changeFields}
		onchange={(changes) => void schedule.changeSelected(changes)}
		busy={schedule.busy}
		error={schedule.actionError}
		onremove={() => void schedule.removeSelected()}
		oncancel={() => schedule.closeDialogs()}
	>
		{scheduleText.bulkRemoveNote}
	</BulkActions>
{/if}
