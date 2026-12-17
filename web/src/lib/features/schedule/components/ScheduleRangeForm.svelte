<script lang="ts" module>
	/** One person's codes over a range; a day that is not scheduled is left out. */
	export type RangeDraft = { userId: string; roleId: string | null; days: { date: string; codeId: string }[] };
</script>

<script lang="ts">
	import { untrack } from 'svelte';
	import type { PoolUser, Role, ShiftCode } from '$lib/api/types';
	import CancelButton from '$lib/components/button/CancelButton.svelte';
	import SaveButton from '$lib/components/button/SaveButton.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import DateRangePanel from '$lib/components/filter/DateRangePanel.svelte';
	import FormPage from '$lib/components/form/FormPage.svelte';
	import FormSection from '$lib/components/form/FormSection.svelte';
	import PickerField from '$lib/components/form/PickerField.svelte';
	import SelectField from '$lib/components/form/SelectField.svelte';
	import { FieldErrors, focusRefused } from '$lib/components/form/field-errors.svelte';
	import { datesIn, formatDayMonth, formatRange, weekdayName, type DateRange } from '$lib/date/range';
	import { assignableRoles } from '$lib/features/roles/assignable';
	import { formatClockRange } from '$lib/format/datetime';
	import { PAGES } from '$lib/nav/pages';
	import { format } from '$lib/text/format';
	import { scheduleText } from '$lib/text/schedule';
	import { termText } from '$lib/text/terms';
	import { MAX_SCHEDULE_DAYS } from '../params';

	/** The choice of a weekday that gets no schedule at all; never a code's id. */
	const NOT_SCHEDULED = 'not-scheduled';

	let {
		pool,
		codes,
		roles,
		startDate = '',
		startUser = '',
		busy,
		error,
		fieldErrors = {},
		onsave,
		onclose
	}: {
		pool: PoolUser[];
		codes: ShiftCode[];
		roles: Role[];
		startDate?: string;
		startUser?: string;
		busy: boolean;
		error: string;
		/** What the server refused, by field name, shown under the field itself. */
		fieldErrors?: Record<string, string>;
		onsave: (value: RangeDraft) => void;
		onclose: () => void;
	} = $props();

	const trail = [{ label: PAGES.schedule.label, href: PAGES.schedule.path }, { label: scheduleText.addAssignment }];

	let userId = $state(untrack(() => startUser));
	let range = $state<DateRange | null>(untrack(() => (startDate ? { from: startDate, to: startDate } : null)));
	let calendar = $state(false);
	let codeId = $state('');
	let roleId = $state('');
	/** The weekdays that differ from the main code, by weekday name; an empty text follows the main code. */
	let codeByWeekday = $state<Record<string, string>>({});
	const errors = new FieldErrors({ user_id: termText.employee, range: termText.range, shift_code_id: scheduleText.shiftCode, role_id: scheduleText.dayRole }, () => fieldErrors);

	// A refusal from the server puts the cursor in the first refused box.
	$effect(() => {
		if (Object.keys(fieldErrors).length > 0) void focusRefused();
	});

	const outletId = $derived(pool.find((person) => person.id === userId)?.outlet_id);
	const codeOptions = $derived(
		codes
			.filter((code) => code.outlet_id === outletId)
			.map((code) => ({
				value: code.id,
				label: code.is_day_off ? format(scheduleText.dayOffCode, { code: code.code }) : code.start_clock && code.end_clock ? `${code.code} · ${formatClockRange(code.start_clock, code.end_clock)}` : code.code
			}))
	);
	const roleOptions = $derived(assignableRoles(roles).map((role) => ({ value: role.id, label: role.name })));
	// Satu hari lebih dari batas sudah cukup untuk tahu rentangnya terlalu panjang.
	const dates = $derived(range ? datesIn(range, MAX_SCHEDULE_DAYS + 1) : []);
	const tooLong = $derived(dates.length > MAX_SCHEDULE_DAYS);
	const weekdays = $derived.by(() => {
		const groups = new Map<string, string[]>();
		for (const date of dates) groups.set(weekdayName(date), [...(groups.get(weekdayName(date)) ?? []), date]);
		return [...groups].map(([name, days]) => ({
			name,
			label: days.length === 1 ? format(scheduleText.weekdayDate, { weekday: name, date: formatDayMonth(days[0]!) }) : format(scheduleText.weekdayCount, { weekday: name, count: days.length })
		}));
	});
	const days = $derived(dates.map((date) => ({ date, codeId: codeByWeekday[weekdayName(date)] || codeId })).filter((day) => day.codeId !== NOT_SCHEDULED));
	const onlyDaysOff = $derived(days.length > 0 && days.every((day) => codes.find((code) => code.id === day.codeId)?.is_day_off));

	/** Codes belong to a branch, so the chosen ones are dropped when the next person works at another branch. */
	function choosePerson(next: string): void {
		const nextOutlet = pool.find((person) => person.id === next)?.outlet_id;
		if (codes.find((code) => code.id === codeId)?.outlet_id === nextOutlet) return;
		codeId = '';
		codeByWeekday = {};
	}

	function refusals(): Record<string, string> {
		const found: Record<string, string> = {};
		if (!userId) found.user_id = scheduleText.employeeRequired;
		if (!range) found.range = scheduleText.rangeRequired;
		else if (tooLong) found.range = format(scheduleText.rangeTooLong, { days: MAX_SCHEDULE_DAYS });
		if (days.some((day) => !day.codeId) || (!range && !codeId)) found.shift_code_id = scheduleText.shiftCodeRequired;
		else if (range && days.length === 0) found.shift_code_id = scheduleText.everyDaySkipped;
		return found;
	}

	// Setelah penyimpanan ditolak, tanda merah hilang begitu isiannya diperbaiki.
	let refused = $state(false);
	$effect(() => {
		if (refused) errors.refresh(refusals());
	});

	function submit(): void {
		refused = !errors.check(refusals());
		if (refused) return;
		onsave({ userId, roleId: onlyDaysOff || !roleId ? null : roleId, days });
	}
</script>

<FormPage title={scheduleText.addAssignment} description={scheduleText.formDescription} stacked {trail} {busy} {onclose}>
	<FormSection icon="calendar-event" title={termText.schedule} description={scheduleText.sectionDescription}>
		<div class="grid items-start gap-2 tablet:grid-cols-3">
			<SelectField label={termText.employee} bind:value={userId} empty={scheduleText.chooseEmployee} required options={pool.map((person) => ({ value: person.id, label: person.name || person.username }))} onchange={choosePerson} error={errors.get('user_id')} />
			<PickerField
				label={termText.range}
				summary={range ? (tooLong ? formatRange(range) : format(scheduleText.rangeDays, { range: formatRange(range), count: dates.length })) : scheduleText.chooseRange}
				chosen={range !== null}
				bind:open={calendar}
				required
				hint={scheduleText.rangeHint}
				error={errors.get('range')}
			>
				<DateRangePanel
					value={range}
					reach="future"
					onselect={(next) => {
						range = next;
						calendar = false;
					}}
				/>
			</PickerField>
			<SelectField label={scheduleText.shiftCode} bind:value={codeId} empty={scheduleText.chooseCode} required disabled={!outletId} options={codeOptions} hint={outletId ? undefined : scheduleText.chooseEmployeeFirst} error={errors.get('shift_code_id')} />
			{#if !onlyDaysOff}
				<SelectField label={scheduleText.dayRoleOptional} bind:value={roleId} empty={scheduleText.noRole} options={roleOptions} hint={scheduleText.dayRoleHint} error={errors.get('role_id')} />
			{/if}
		</div>
	</FormSection>
	{#if dates.length > 1 && !tooLong && outletId}
		<FormSection icon="calendar-week" title={scheduleText.dayCodesTitle} description={scheduleText.dayCodesDescription}>
			<div class="grid items-start gap-2 tablet:grid-cols-3">
				{#each weekdays as weekday (weekday.name)}
					<SelectField label={weekday.label} bind:value={() => codeByWeekday[weekday.name] ?? '', (next) => (codeByWeekday[weekday.name] = next)} empty={scheduleText.sameCode} options={[...codeOptions, { value: NOT_SCHEDULED, label: scheduleText.notScheduled }]} />
				{/each}
			</div>
		</FormSection>
	{/if}
	{#if error && errors.count === 0}
		<div class="mt-4"><Banner tone="danger" icon="alert-triangle">{error}</Banner></div>
	{/if}

	{#snippet footer()}
		<SaveButton {busy} onclick={submit} />
		<CancelButton disabled={busy} onclick={onclose} />
	{/snippet}
</FormPage>
