<script lang="ts">
	import Card from '$lib/components/card/Card.svelte';
	import { noMatchText } from '$lib/components/filter/no-match';
	import Notice from '$lib/components/card/Notice.svelte';
	import ShiftCodeBadge from '$lib/components/card/ShiftCodeBadge.svelte';
	import Pager from '$lib/components/pager/Pager.svelte';
	import { pageOf } from '$lib/components/pager/page-of';
	import { dayInList, dayLabel, formatDate, todayIso } from '$lib/date/range';
	import { personSchedulePath } from '$lib/nav/pages';
	import { format } from '$lib/text/format';
	import { termText } from '$lib/text/terms';
	import { scheduleText } from '$lib/text/schedule';
	import { dayTone } from '../day-tone';
	import AttendanceMark from './AttendanceMark.svelte';
	import OvertimeMark from './OvertimeMark.svelte';
	import type { DayEdit } from '../day-edit.svelte';
	import type { ScheduleState } from '../schedule.svelte';

	/** The phone view: one short card per person whatever the length of the range; the days unfold on request, and nothing can be dragged by scrolling. */
	let { schedule, edit }: { schedule: ScheduleState; edit: DayEdit } = $props();

	const today = todayIso();
	const noMatch = $derived(noMatchText('karyawan', schedule.search !== '', schedule.filters.chosen('peran')));
	const shown = $derived(pageOf(schedule.people, schedule.page));
	let opened = $state<string[]>([]);
	/** A week or less fits on the card as it is. */
	const short = $derived(schedule.dates.length <= 7);

	/** What each person on this page has in the range: the days per shift code, the days off, and the days without either. */
	const summaries = $derived.by(() => {
		const found = new Map(shown.rows.map(([userId]) => [userId, { codes: new Map<string | null, number>(), off: 0, leave: 0, empty: 0 }]));
		for (const date of schedule.dates) {
			const filled = new Set<string>();
			for (const item of schedule.itemsOn(date)) {
				const codes = found.get(item.user_id)?.codes;
				codes?.set(item.shift_code_id, (codes.get(item.shift_code_id) ?? 0) + 1);
				filled.add(item.user_id);
			}
			for (const item of schedule.daysOffOn(date)) {
				const summary = found.get(item.user_id);
				if (summary) summary.off += 1;
				filled.add(item.user_id);
			}
			for (const [userId, summary] of found) {
				if (schedule.leaveOn(userId, date)) summary.leave += 1;
				else if (!filled.has(userId)) summary.empty += 1;
			}
		}
		return found;
	});
</script>

{#snippet count(days: number)}<span class="shrink-0 font-semibold text-slate-800">{format(scheduleText.daysCount, { count: days })}</span>{/snippet}

{#snippet dayName(date: string)}
	{@const label = dayLabel(date)}
	<span class="text-xs {label.sunday ? 'text-danger-700' : 'text-slate-500'}">{label.weekday}</span>
	<span class="text-xs font-semibold text-slate-800">{dayInList(date, schedule.dates)}</span>
{/snippet}

{#snippet days(userId: string, name: string, named: boolean)}
	{#each schedule.dates as date (date)}
		{@const items = schedule.itemsOn(date).filter((item) => item.user_id === userId)}
		{@const off = schedule.daysOffOn(date).some((item) => item.user_id === userId)}
		{@const leave = schedule.leaveOn(userId, date)}
		{@const editable = edit.mayEdit(userId)}
		<svelte:element
			this={editable ? 'button' : 'span'}
			type={editable ? 'button' : undefined}
			role={editable ? 'button' : undefined}
			aria-label={editable ? format(scheduleText.assignPersonDate, { name, date: formatDate(date) }) : undefined}
			onclick={editable ? () => edit.open(userId, date) : undefined}
			class="flex min-h-11 min-w-0 flex-col items-center justify-center gap-0.5 rounded-md py-1 {editable ? 'active:bg-brand-line' : ''} {date === today ? 'bg-brand-tint' : ''}"
		>
			{#if named}{@render dayName(date)}{/if}
			{#each items as item (item.id)}
				<ShiftCodeBadge code={schedule.codeOf(item.shift_code_id)} dense />
				<AttendanceMark record={schedule.attendanceFor(item)} {leave} missed={schedule.missed(item)} dense />
			{/each}
			{#if off}<span class="px-1 py-0.5 text-xs {dayTone.off}">{termText.dayOff}</span>{:else if items.length === 0 && !leave}<span class="px-2 py-0.5 text-xs {dayTone.empty}">{#if editable}<i class="ti ti-plus" aria-hidden="true"></i>{:else}–{/if}</span>{/if}
			<OvertimeMark items={schedule.overtimeOn(userId, date)} dense />
			{#if items.length === 0}<AttendanceMark {leave} dense />{/if}
		</svelte:element>
	{/each}
{/snippet}

{#if schedule.people.length === 0 || !schedule.range}
	<Card flush><Notice text={noMatch ?? scheduleText.noScheduledEmployees} /></Card>
{:else}
	{#if short}
		<div class="rounded-xl border border-brand-line bg-white">
			<div class="sticky -top-3 z-10 grid grid-cols-7 gap-1 rounded-t-xl border-b border-brand-line bg-white px-3 py-1.5 hp-besar:-top-4" aria-hidden="true">
				{#each schedule.dates as date (date)}
					<span class="flex flex-col items-center rounded-md {date === today ? 'bg-brand-tint' : ''}">{@render dayName(date)}</span>
				{/each}
			</div>
			<ul class="divide-y divide-brand-line">
				{#each shown.rows as [userId, name] (userId)}
					<li>
						<a href={personSchedulePath(userId, schedule.range)} aria-label={format(scheduleText.scheduleOf, { date: name })} class="flex min-h-9 items-center justify-between gap-2 px-3 pt-1 text-sm font-semibold text-slate-800 active:bg-brand-page">
							<span class="min-w-0 wrap-break-word">{name}</span><i class="ti ti-chevron-right shrink-0 text-slate-400" aria-hidden="true"></i>
						</a>
						<div class="grid grid-cols-7 gap-1 px-3 pb-1">{@render days(userId, name, false)}</div>
					</li>
				{/each}
			</ul>
		</div>
	{:else}
	<ul class="flex flex-col gap-2">
		{#each shown.rows as [userId, name] (userId)}
			{@const summary = summaries.get(userId)!}
			{@const spread = opened.includes(userId)}
			<li class="rounded-xl border border-brand-line bg-white p-3">
				<a href={personSchedulePath(userId, schedule.range)} aria-label={format(scheduleText.scheduleOf, { date: name })} class="block active:bg-brand-page">
					<span class="flex items-center justify-between gap-2">
						<span class="min-w-0 text-sm font-semibold text-slate-800 wrap-break-word">{name}</span>
						<span class="flex shrink-0 items-center gap-1 text-sm font-semibold text-brand">{schedule.canArrange ? scheduleText.setDaysTitle : scheduleText.viewSchedule}<i class="ti ti-chevron-right" aria-hidden="true"></i></span>
					</span>
					<span class="mt-2 flex flex-col gap-1.5 text-xs text-slate-500">
						{#each summary.codes as [codeId, days] (codeId)}
							<span class="flex items-center justify-between gap-2"><ShiftCodeBadge code={schedule.codeOf(codeId)} showTime />{@render count(days)}</span>
						{/each}
						{#if summary.off > 0}<span class="flex items-center justify-between gap-2">{scheduleText.dayOffLower}{@render count(summary.off)}</span>{/if}
						{#if summary.leave > 0}<span class="flex items-center justify-between gap-2">{scheduleText.leaveOrSick}{@render count(summary.leave)}</span>{/if}
						{#if summary.empty > 0}<span class="flex items-center justify-between gap-2">{scheduleText.notSet}{@render count(summary.empty)}</span>{/if}
					</span>
				</a>
				<button type="button" aria-expanded={spread} class="mt-1 flex min-h-10 items-center gap-1 text-xs font-semibold text-brand" onclick={() => (opened = spread ? opened.filter((id) => id !== userId) : [...opened, userId])}>
					{spread ? scheduleText.hideDays : scheduleText.showDays}<i class="ti {spread ? 'ti-chevron-up' : 'ti-chevron-down'}" aria-hidden="true"></i>
				</button>
				{#if spread}
					<div class="grid grid-cols-7 gap-1">
						{@render days(userId, name, true)}
					</div>
				{/if}
			</li>
		{/each}
	</ul>
	{/if}
	<Pager page={shown.page} total={schedule.people.length} unit="karyawan" disabled={schedule.loading} onchange={(next) => (schedule.page = next)} />
{/if}
