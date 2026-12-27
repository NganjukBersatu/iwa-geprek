<script lang="ts">
	import Button from '$lib/components/button/Button.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import Modal from '$lib/components/dialog/Modal.svelte';
	import BranchField from '$lib/components/form/BranchField.svelte';
	import ConfirmDialog from '$lib/components/dialog/ConfirmDialog.svelte';
	import { noMatchText } from '$lib/components/filter/no-match';
	import SearchBox from '$lib/components/filter/SearchBox.svelte';
	import SelectField from '$lib/components/form/SelectField.svelte';
	import TextField from '$lib/components/form/TextField.svelte';
	import { dateRuns, formatDate, formatRange } from '$lib/date/range';
	import { formatRupiah } from '$lib/format/currency';
	import { formatClockRange, formatDuration, formatTime } from '$lib/format/datetime';
	import { assignmentPath } from '$lib/nav/pages';
	import { actionText } from '$lib/text/actions';
	import { format } from '$lib/text/format';
	import { scheduleText } from '$lib/text/schedule';
	import type { DayOvertime } from '$lib/api/types';
	import { STATUS_LABELS } from '../../attendance-list/labels';
	import type { DayEdit } from '../day-edit.svelte';
	import ScheduleRangeField from './ScheduleRangeField.svelte';
	import TapChoice from './TapChoice.svelte';

	/** Who, which shift, which days, save: one sheet for one person or many. */
	let { edit }: { edit: DayEdit } = $props();

	const NOTE_LENGTH = 500;
	/** The first tap asks, the second removes. */
	let removing = $state('');

	const NAMES_SHOWN = 3;
	let search = $state('');

	const shown = $derived(edit.staff.filter((person) => [edit.nameOf(person), person.username].some((text) => text.toLowerCase().includes(search.toLowerCase()))));
	const everyone = $derived(shown.length > 0 && shown.every((person) => edit.people.has(person.id)));
	const names = $derived(edit.who.length > NAMES_SHOWN ? format(scheduleText.namesAndMore, { names: edit.who.slice(0, NAMES_SHOWN).join(', '), count: edit.who.length - NAMES_SHOWN }) : edit.who.join(', '));
	const missing = $derived(edit.codeIds.length === 0 && !edit.off ? scheduleText.pickShiftFirst : edit.weekdays.size === 0 ? scheduleText.pickDayFirst : edit.reach === 'dates' && !edit.range ? scheduleText.pickDatesFirst : '');
	const spans = (dates: string[]): string => dateRuns(dates, () => '').map((run) => formatRange({ from: run[0]!, to: run.at(-1)! })).join('; ');

	const overtimeHours = (item: DayOvertime): string => formatClockRange(formatTime(item.started_at), item.ended_at ? formatTime(item.ended_at) : null);
	const overtimeLength = (item: DayOvertime): string => (item.ended_at ? formatDuration(Math.round((Date.parse(item.ended_at) - Date.parse(item.started_at)) / 60_000)) : '');

	function pickPeople(): void {
		search = '';
		edit.mode = 'people';
	}
</script>

{#snippet toggle(label: string, on: boolean, onclick: () => void, name?: string)}
	<button type="button" aria-pressed={on} aria-label={name} disabled={edit.saving} {onclick} class="min-h-11 min-w-0 rounded-lg border text-sm font-semibold {on ? 'border-brand bg-brand text-brand-on' : 'border-brand-line bg-white text-slate-600'}">{label}</button>
{/snippet}

{#if edit.target || edit.arranging}
	{@const target = edit.target}
	<Modal
		open
		compact
		size="sm"
		title={target && edit.mode !== 'people' ? edit.name : scheduleText.arrangeAction}
		description={edit.mode === 'people' ? scheduleText.pickPeopleHint : target ? format(scheduleText.dayNow, { day: edit.dayName, date: formatDate(target.date), shift: edit.current }) : undefined}
		busy={edit.saving}
		onclose={() => edit.close()}
	>
		{#if edit.mode === 'people'}
		<div class="flex flex-col gap-3">
			{#if !target}<BranchField bind:value={edit.branch} onchange={() => edit.changeBranch()} />{/if}
			{#if edit.branch}
				<SearchBox value={search} label={scheduleText.searchEmployee} placeholder={scheduleText.searchEmployee} onsearch={(query) => (search = query.trim())} />
				{#if shown.length === 0}
					<Notice text={noMatchText('karyawan', search !== '', false) ?? scheduleText.noActiveEmployees} />
				{:else}
					<TapChoice title={format(scheduleText.everyPerson, { count: shown.length })} chosen={everyone} onclick={() => edit.toggleEveryone(shown)} />
					<ul class="divide-y divide-slate-100">
						{#each shown as person (person.id)}
							{@const picked = edit.people.has(person.id)}
							<li>
								<button type="button" aria-pressed={picked} class="flex min-h-11 w-full items-center gap-3 px-3 text-left text-sm" onclick={() => edit.togglePerson(person.id)}>
									<i class="ti {picked ? 'ti-square-check text-brand' : 'ti-square text-slate-400'} shrink-0 text-xl" aria-hidden="true"></i>
									<span class="min-w-0 flex-1 wrap-break-word {picked ? 'font-semibold text-brand-ink' : 'text-slate-700'}">{edit.nameOf(person)}</span>
								</button>
							</li>
						{/each}
					</ul>
				{/if}
			{/if}
			{#if edit.error}<Banner tone="danger" icon="alert-triangle">{edit.error}</Banner>{/if}
		</div>
		{:else if edit.mode === 'trade'}
		<div class="flex flex-col gap-4">
			{#if edit.heldItems.length > 1}
				<SelectField label={scheduleText.tradeWhich} bind:value={edit.tradeId} options={edit.heldItems.map((item) => ({ value: item.id, label: edit.choices.find((code) => code.id === item.shift_code_id)?.code ?? scheduleText.noCode }))} disabled={edit.saving} />
			{/if}
			<SelectField label={scheduleText.tradeWith} bind:value={edit.partner} empty={scheduleText.tradePick} options={edit.partners} disabled={edit.saving} onchange={() => edit.pickPartner()} />
			<TextField label={scheduleText.tradeDate} type="date" bind:value={() => edit.toDate, (value) => { edit.toDate = value; edit.pickDate(); }} disabled={edit.saving} />
			{#if edit.error}<Banner tone="danger" icon="alert-triangle">{edit.error}</Banner>{/if}
		</div>
		{:else if edit.mode === 'overtime'}
		<div class="flex flex-col gap-4">
			{#if edit.overtime.length > 0}
				<ul class="divide-y divide-brand-line rounded-lg border border-brand-line">
					{#each edit.overtime as item (item.id)}
						<li class="flex items-center gap-2 px-3 py-2 text-sm">
							<span class="min-w-0 flex-1 wrap-break-word"><span class="font-semibold text-brand-ink">{overtimeHours(item)}</span>{#if item.note}<span class="block text-xs text-slate-500">{item.note}</span>{/if}</span>
							{#if removing === item.id}
								<Button class="max-tablet:h-11!" label={scheduleText.overtimeRemoveConfirm} variant="danger" small disabled={edit.saving} onclick={() => void edit.removeOvertime(item.id)} />
							{:else}
								<Button class="max-tablet:h-11!" label={actionText.remove} variant="danger" small disabled={edit.saving} onclick={() => (removing = item.id)} />
							{/if}
						</li>
					{/each}
				</ul>
			{/if}
			<div class="grid grid-cols-2 gap-3">
				<TextField label={scheduleText.overtimeFrom} type="time" bind:value={edit.overtimeFrom} disabled={edit.saving} />
				<TextField label={scheduleText.overtimeTo} type="time" bind:value={edit.overtimeTo} disabled={edit.saving} />
			</div>
			<TextField label={scheduleText.overtimeNote} bind:value={edit.overtimeNote} disabled={edit.saving} maxlength={NOTE_LENGTH} />
			{#if edit.error}<Banner tone="danger" icon="alert-triangle">{edit.error}</Banner>{/if}
		</div>
		{:else}
		<div class="flex flex-col gap-4">
			{#if target && (edit.offDays.length > 0 || edit.leaves.length > 0 || edit.shifts.length > 0 || edit.overtime.length > 0)}
				<ul class="divide-y divide-brand-line rounded-lg border border-brand-line text-sm">
					{#each edit.offDays as off (off.id)}
						<li class="px-3 py-2 wrap-break-word">
							<span class="font-semibold text-brand-ink">{scheduleText.dayOff} · {formatDate(off.date)}</span>
							<span class="block text-xs text-slate-600">{off.is_regular ? scheduleText.everyWeek : scheduleText.certainDates}</span>
							{#if off.note}<span class="block text-xs text-slate-500">{off.note}</span>{/if}
						</li>
					{/each}
					{#each edit.leaves as leave (leave.id)}
						<li class="px-3 py-2 wrap-break-word">
							<span class="font-semibold text-brand-ink">{STATUS_LABELS[leave.type]} · {formatDate(target.date)}</span>
							{#if leave.reason}<span class="block text-xs text-slate-500">{leave.reason}</span>{/if}
						</li>
					{/each}
					{#each edit.shifts as shift (shift.id)}
						<li class="px-3 py-2 wrap-break-word">
							<span class="font-semibold text-brand-ink">{[shift.code, shift.hours].filter(Boolean).join(' · ')}</span>
							{#if edit.attendanceFailed}
								<span class="block text-xs text-slate-500">{scheduleText.attendanceNotShown}</span>
							{:else if edit.attendanceReady}
								{@const record = shift.record}
								<span class="block text-xs text-slate-600">
									{#if !record}
										{scheduleText.notClockedIn}
									{:else if !record.clock_in_at}
										{STATUS_LABELS[record.status]}
									{:else}
										{STATUS_LABELS[record.status]} · {format(scheduleText.clockedIn, { time: formatTime(record.clock_in_at) })} · {record.clock_out_at ? format(scheduleText.clockedOut, { time: formatTime(record.clock_out_at) }) : scheduleText.notClockedOut}
									{/if}
								</span>
								{#if record}
									{@const late = [record.late_minutes > 0 && format(scheduleText.lateBy, { minutes: record.late_minutes }), record.penalty > 0 && format(scheduleText.penaltyOf, { amount: formatRupiah(record.penalty) })].filter(Boolean).join(' · ')}
									{#if late}<span class="block text-xs text-warning-700">{late}</span>{/if}
									{#if record.note}<span class="block text-xs text-slate-500">{record.note}</span>{/if}
									{#if record.outside_schedule_reason}<span class="block text-xs text-slate-500">{format(scheduleText.outsideSchedule, { reason: record.outside_schedule_reason })}</span>{/if}
								{/if}
							{/if}
						</li>
					{/each}
					{#each edit.overtime as item (item.id)}
						<li class="px-3 py-2 wrap-break-word">
							<span class="font-semibold text-brand-ink">{[format(scheduleText.overtimeMark, { hours: overtimeHours(item) }), overtimeLength(item)].filter(Boolean).join(' · ')}</span>
							{#if item.note}<span class="block text-xs text-slate-500">{item.note}</span>{/if}
						</li>
					{/each}
				</ul>
			{/if}
			<button type="button" disabled={edit.saving} class="flex min-h-11 items-center gap-2 rounded-lg bg-brand-soft px-3 py-2 text-left text-sm" onclick={pickPeople}>
				<i class="ti ti-users shrink-0 text-lg text-brand" aria-hidden="true"></i>
				<span class="min-w-0 flex-1 font-semibold wrap-break-word text-brand-ink">{names}</span>
				<span class="shrink-0 font-semibold text-brand">{scheduleText.addPeople}</span>
			</button>
			<section class="flex flex-col gap-2">
				<h3 class="text-xs font-semibold text-slate-600">{scheduleText.shiftCode}</h3>
				{#each edit.choices as code (code.id)}
					<TapChoice title={code.code} note={formatClockRange(code.start_clock, code.end_clock)} chosen={edit.codeIds.includes(code.id)} disabled={edit.saving} onclick={() => edit.toggle(code)} />
				{:else}
					<Notice text={scheduleText.noWorkCodes} />
				{/each}
				<TapChoice title={scheduleText.dayOff} chosen={edit.off} disabled={edit.saving} onclick={() => edit.toggleOff()} />
			</section>
			{#if edit.mayRepeat}
			<section class="flex flex-col gap-2">
				<h3 class="text-xs font-semibold text-slate-600">{scheduleText.holdsFor}</h3>
				<div class="grid grid-cols-2 gap-2">
					{@render toggle(scheduleText.certainDates, edit.reach === 'dates', () => edit.setReach('dates'))}
					{@render toggle(scheduleText.everyWeek, edit.reach === 'weekly', () => edit.setReach('weekly'))}
				</div>
				{#if edit.reach === 'dates'}<ScheduleRangeField label={scheduleText.shownDates} range={edit.range} required onselect={(range) => edit.setRange(range)} />{/if}
				{#if edit.picksDays}
					<div class="grid grid-cols-7 gap-1">
						{#each scheduleText.weekdays as name, day (day)}{@render toggle(name.slice(0, 3), edit.weekdays.has(day), () => edit.toggleWeekday(day), name)}{/each}
					</div>
				{/if}
			</section>
			{/if}
			<div class="flex flex-wrap gap-2">
				{#if edit.heldItems.length > 0}<Button class="max-tablet:h-11!" label={scheduleText.tradeAction} icon="arrows-exchange" variant="tertiary" small disabled={edit.saving} onclick={() => void edit.startTrade()} />
				<Button class="max-tablet:h-11!" label={scheduleText.overtimeAction} icon="clock-plus" variant="tertiary" small disabled={edit.saving} onclick={() => edit.startOvertime()} />{/if}
				{#each edit.heldItems as item (item.id)}<Button class="max-tablet:h-11!" label={edit.heldItems.length > 1 ? format(scheduleText.attendanceOf, { shift: edit.choices.find((code) => code.id === item.shift_code_id)?.code ?? scheduleText.noCode }) : scheduleText.attendanceAction} icon="clipboard-check" variant="tertiary" small href={assignmentPath(item.id)} />{/each}
				{#if edit.filled}<Button class="max-tablet:h-11!" label={scheduleText.emptyDay} icon="eraser" variant="tertiary" small disabled={edit.saving} onclick={() => void edit.empty()} />{/if}
			</div>
			{#if edit.error}<Banner tone="danger" icon="alert-triangle">{edit.error}</Banner>{/if}
		</div>
		{/if}
		{#snippet footer()}
			{#if edit.mode === 'trade'}
			<Button class="max-tablet:h-11!" label={actionText.cancel} disabled={edit.saving} onclick={() => (edit.mode = 'day')} />
			<Button class="max-tablet:h-11!" label={actionText.save} variant="primary" disabled={edit.saving || !edit.tradeReady} loading={edit.saving} onclick={() => void edit.saveTrade()} />
			{:else if edit.mode === 'overtime'}
			<Button class="max-tablet:h-11!" label={actionText.cancel} disabled={edit.saving} onclick={() => (edit.mode = 'day')} />
			<Button class="max-tablet:h-11!" label={scheduleText.overtimeSave} variant="primary" disabled={edit.saving || !edit.overtimeReady} loading={edit.saving} onclick={() => void edit.saveOvertime()} />
			{:else if edit.mode === 'people'}
			<Button class="max-tablet:h-11!" label={edit.people.size > 0 ? format(scheduleText.continueWith, { count: edit.people.size }) : scheduleText.pickPeopleFirst} variant="primary" disabled={edit.people.size === 0} onclick={() => (edit.mode = 'day')} />
			{:else}
			<Button class="max-tablet:h-11!" label={actionText.cancel} disabled={edit.saving} onclick={() => edit.close()} />
			<Button class="max-tablet:h-11!" label={missing || actionText.save} variant="primary" disabled={edit.saving || !edit.ready} loading={edit.saving} onclick={() => void edit.save()} />
			{/if}
		{/snippet}
	</Modal>

	<ConfirmDialog open={edit.asked !== null} title={scheduleText.arrangeAskTitle} confirmLabel={scheduleText.replaceWithThis} busy={edit.saving} onconfirm={() => void edit.answer(true)} oncancel={() => (edit.asked = null)}>
		{@const own = edit.asked ?? []}
		<p>{format(scheduleText.ownDaysNote, { count: own.reduce((total, person) => total + person.dates.length, 0) })}</p>
		<ul class="my-2 list-disc pl-5 text-brand-ink">
			{#each own as person (person.user_id)}<li>{format(scheduleText.ownDaysLine, { name: edit.staff.find((item) => item.id === person.user_id)?.name ?? '', dates: spans(person.dates) })}</li>{/each}
		</ul>
		<Button class="max-tablet:h-11!" label={scheduleText.keepOwn} disabled={edit.saving} onclick={() => void edit.answer(false)} />
	</ConfirmDialog>
{/if}
