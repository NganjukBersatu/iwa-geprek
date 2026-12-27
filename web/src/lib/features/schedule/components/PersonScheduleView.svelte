<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { goto } from '$app/navigation';
	import Button from '$lib/components/button/Button.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import ShiftCodeBadge from '$lib/components/card/ShiftCodeBadge.svelte';
	import Pager from '$lib/components/pager/Pager.svelte';
	import { pageOf } from '$lib/components/pager/page-of';
	import PageIntro from '$lib/components/header/PageIntro.svelte';
	import { formatDayMonth, todayIso, weekdayName, type DateRange } from '$lib/date/range';
	import { PAGES, assignmentPath, personSchedulePath } from '$lib/nav/pages';
	import type { Assignment } from '$lib/api/types';
	import { actionText } from '$lib/text/actions';
	import { termText } from '$lib/text/terms';
	import { scheduleText } from '$lib/text/schedule';
	import { memoryKey, remember } from '$lib/stores/memory';
	import { RANGE_FILTER } from '../params';
	import { PersonSchedule } from '../person-schedule.svelte';
	import { DayEdit } from '../day-edit.svelte';
	import { dayTone } from '../day-tone';
	import AttendanceMark from './AttendanceMark.svelte';
	import DayEditDialog from './DayEditDialog.svelte';
	import OvertimeMark from './OvertimeMark.svelte';
	import ScheduleRangeField from './ScheduleRangeField.svelte';

	let { userId, range }: { userId: string; range: DateRange } = $props();

	const schedule = untrack(() => new PersonSchedule(userId, range));
	const edit = untrack(() => new DayEdit(schedule));
	const today = todayIso();
	let page = $state(1);
	const visible = $derived(pageOf(schedule.dates, page));
	const title = $derived(schedule.name || scheduleText.personTitle);

	onMount(() => void schedule.load());

	/** Remembered as on the schedule page, so going back shows the same dates. */
	function changeRange(next: DateRange): void {
		remember(memoryKey.filter(RANGE_FILTER), next);
		void goto(personSchedulePath(userId, next), { replaceState: true });
	}
</script>

{#snippet shift(item: Assignment)}
	<ShiftCodeBadge code={schedule.codeOf(item.shift_code_id)} showTime />
	{#if item.role_name}<span class="text-xs text-slate-500">{item.role_name}</span>{/if}
	<OvertimeMark items={schedule.overtimeOn(userId, item.date)} />
	<AttendanceMark record={schedule.attendanceFor(item)} leave={schedule.leaveOn(item.date)} missed={schedule.missed(item)} />
{/snippet}

{#snippet row(date: string)}
	{@const items = schedule.itemsOn(date)}
	{@const off = schedule.daysOffOn(date).length > 0}
	{@const leave = schedule.leaveOn(date)}
	{@const editable = edit.mayEdit(userId)}
	<li aria-current={date === today ? 'date' : undefined}>
		<svelte:element
			this={editable ? 'button' : 'div'}
			type={editable ? 'button' : undefined}
			role={editable ? 'button' : undefined}
			onclick={editable ? () => edit.open(userId, date) : undefined}
			class="flex min-h-14 w-full items-center gap-3 px-4 py-2 text-left {editable ? 'hover:bg-brand-page active:bg-brand-soft' : ''} {date === today ? 'relative before:absolute before:inset-y-0 before:left-0 before:w-1 before:bg-brand' : ''}"
		>
			<span class="w-20 shrink-0 tablet:w-24">
				<span class="block text-sm font-semibold text-slate-800">{weekdayName(date)}</span>
				<span class="block text-xs {date === today ? 'font-semibold text-brand' : 'text-slate-500'}">{formatDayMonth(date)}</span>
			</span>
			<span class="flex min-w-0 flex-1 flex-col items-start gap-1">
				{#each items as item (item.id)}
					{#if editable}<span class="flex flex-wrap items-center gap-x-2 gap-y-1">{@render shift(item)}</span>
					{:else}<a href={assignmentPath(item.id)} class="flex min-h-11 flex-wrap items-center gap-x-2 gap-y-1">{@render shift(item)}</a>{/if}
				{/each}
				{#if off}
					<span class="px-2 py-0.5 text-xs {dayTone.off}">{termText.dayOff}</span>
				{:else if items.length === 0 && !leave}
					<span class="px-2 py-0.5 text-xs {dayTone.empty}">{scheduleText.notSet}</span>
				{/if}
				{#if items.length === 0}<AttendanceMark {leave} />{/if}
			</span>
			{#if editable}<i class="ti ti-chevron-right shrink-0 text-slate-400" aria-hidden="true"></i>{/if}
		</svelte:element>
	</li>
{/snippet}

<div class="flex flex-col gap-4">
	<PageIntro {title} items={[{ label: PAGES.schedule.label, href: PAGES.schedule.path }, { label: title }]} />

	<Card>
		<ScheduleRangeField steps label={scheduleText.shownDates} {range} onselect={changeRange} />
	</Card>

	{#if schedule.error}
		<Banner tone="danger" icon="alert-triangle">
			{schedule.error}
			{#snippet action()}<Button label={actionText.retry} onclick={() => void schedule.load()} />{/snippet}
		</Banner>
	{:else if schedule.loading}
		<Notice loading text={scheduleText.personLoading} />
	{:else}
		{#if schedule.attendanceFailed}
			<Banner tone="warning" icon="alert-triangle" title={scheduleText.attendanceLoadFailedTitle}>{scheduleText.attendanceLoadFailedHint}</Banner>
		{/if}
		{#if edit.mayEdit(userId)}
			<Button label={scheduleText.arrangeAction} icon="calendar-plus" variant="primary" class="w-full max-tablet:h-11! tablet:w-fit" onclick={() => edit.arrange([userId])} />
		{/if}
		<Card flush>
			<ul class="divide-y divide-slate-100">
				{#each visible.rows as date (date)}{@render row(date)}{/each}
			</ul>
		</Card>
		<!-- Sampai seminggu semua harinya sudah terlihat. -->
		{#if schedule.dates.length > 7}<Pager page={visible.page} total={schedule.dates.length} unit="hari" onchange={(next) => (page = next)} />{/if}
	{/if}
</div>

<DayEditDialog {edit} />
