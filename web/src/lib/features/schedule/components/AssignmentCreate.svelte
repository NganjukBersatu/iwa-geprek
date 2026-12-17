<script lang="ts">
	import { page } from '$app/state';
	import { api } from '$lib/api';
	import type { OccupiedDay, PoolUser, RangeResult, RangeSave, Role, ShiftCode } from '$lib/api/types';
	import { userMessage } from '$lib/api/user-message';
	import ConfirmDialog from '$lib/components/dialog/ConfirmDialog.svelte';
	import { formatDate, formatRange, type DateRange } from '$lib/date/range';
	import { PAGES } from '$lib/nav/pages';
	import { format } from '$lib/text/format';
	import { createText } from '$lib/text/record-detail';
	import { scheduleText } from '$lib/text/schedule';
	import RecordCreateView from '../../record-detail/components/RecordCreateView.svelte';
	import { RecordCreateState } from '../../record-detail/record-create.svelte';
	import { SCHEDULE_DATE_PARAM, SCHEDULE_USER_PARAM } from '../params';
	import ScheduleRangeForm, { type RangeDraft } from './ScheduleRangeForm.svelte';

	type CreateContext = { pool: PoolUser[]; codes: ShiftCode[]; roles: Role[] };
	type Saved = { result: RangeResult; user: string; range: DateRange };
	/** A range that meets days already filled, waiting for the admin's answer. */
	type Pending = { body: RangeSave; user: string; replaced: OccupiedDay[]; kept: OccupiedDay[]; save: (body: RangeSave) => void };

	const startDate = page.url.searchParams.get(SCHEDULE_DATE_PARAM) ?? '';
	const startUser = page.url.searchParams.get(SCHEDULE_USER_PARAM) ?? '';

	let checking = $state(false);
	let checkError = $state('');
	let pending = $state<Pending | null>(null);

	const create = new RecordCreateState<Saved, RangeSave, CreateContext>({
		context: async () => {
			const [pool, codes, roles] = await Promise.all([api.schedule.pool(), api.schedule.codes(), api.roles.list()]);
			return { pool, codes, roles };
		},
		create: async (body) => ({ result: await api.schedule.ranges.save(body), user: nameOf(body.user_id), range: { from: body.days[0]!.date, to: body.days.at(-1)!.date } }),
		name: (saved) => saved.user,
		message: ({ result, user, range }) => {
			const main = result.saved > 0 ? format(scheduleText.rangeSaved, { name: user, count: result.saved, range: formatRange(range) }) : format(scheduleText.rangeUnchanged, { name: user });
			return result.kept.length > 0 ? `${main} ${format(scheduleText.rangeKept, { count: result.kept.length })}` : main;
		},
		after: () => PAGES.schedule.path,
		text: createText('jadwal')
	});

	function nameOf(userId: string): string {
		const person = create.context?.pool.find((item) => item.id === userId);
		return person?.name || person?.username || '';
	}

	/** Nothing is saved while a day is already filled: the days are shown first, and only those shown may be replaced. */
	async function review(draft: RangeDraft, save: (body: RangeSave) => void): Promise<void> {
		const range = { user_id: draft.userId, role_id: draft.roleId, days: draft.days.map((day) => ({ date: day.date, shift_code_id: day.codeId })) };
		checking = true;
		checkError = '';
		try {
			const occupied = await api.schedule.ranges.check(range);
			const replaced = occupied.filter((day) => !day.kept_reason);
			const body: RangeSave = { ...range, replace_dates: replaced.map((day) => day.date) };
			const kept = occupied.filter((day) => day.kept_reason);
			if (occupied.length === 0) save(body);
			else if (kept.length === range.days.length) checkError = format(scheduleText.allKept, { reason: [...new Set(kept.map((day) => day.kept_reason))].join(', ') });
			else pending = { body, user: nameOf(draft.userId), replaced, kept, save };
		} catch (cause) {
			checkError = userMessage(cause, scheduleText.checkFailed);
		} finally {
			checking = false;
		}
	}

	function confirm({ body, save }: Pending): void {
		pending = null;
		save(body);
	}

	const currentOf = (day: OccupiedDay): string => day.current.join(', ');
</script>

<RecordCreateView {create} back={PAGES.schedule}>
	{#snippet form(props)}
		<ScheduleRangeForm
			pool={props.context?.pool ?? []}
			codes={props.context?.codes ?? []}
			roles={props.context?.roles ?? []}
			{startDate}
			{startUser}
			busy={props.busy || checking}
			error={checkError || props.error}
			fieldErrors={props.fieldErrors}
			onsave={(draft) => void review(draft, props.onsave)}
			onclose={props.onclose}
		/>
	{/snippet}
</RecordCreateView>

{#if pending}
	{@const asked = pending}
	<ConfirmDialog
		open
		title={asked.replaced.length > 0 ? scheduleText.occupiedTitle : scheduleText.keptTitle}
		confirmLabel={asked.replaced.length > 0 ? scheduleText.replaceConfirm : scheduleText.keptConfirm}
		danger={asked.replaced.length > 0}
		onconfirm={() => confirm(asked)}
		oncancel={() => (pending = null)}
	>
		{#if asked.replaced.length > 0}
			<p>{format(scheduleText.occupiedNote, { name: asked.user, count: asked.replaced.length })}</p>
			<ul class="mt-2 list-disc pl-5 text-brand-ink">
				{#each asked.replaced as day (day.date)}<li>{format(scheduleText.occupiedLine, { date: formatDate(day.date), current: currentOf(day) })}</li>{/each}
			</ul>
		{/if}
		{#if asked.kept.length > 0}
			<p class={asked.replaced.length > 0 ? 'mt-3' : ''}>{format(scheduleText.keptNote, { count: asked.kept.length })}</p>
			<ul class="mt-2 list-disc pl-5 text-brand-ink">
				{#each asked.kept as day (day.date)}<li>{format(scheduleText.keptLine, { date: formatDate(day.date), current: currentOf(day), reason: day.kept_reason ?? '' })}</li>{/each}
			</ul>
		{/if}
	</ConfirmDialog>
{/if}
