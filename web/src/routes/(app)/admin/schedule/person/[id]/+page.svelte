<script lang="ts">
	import { page } from '$app/state';
	import { presetRange, type DateRange } from '$lib/date/range';
	import PersonScheduleView from '$lib/features/schedule/components/PersonScheduleView.svelte';
	import { SCHEDULE_FROM_PARAM, SCHEDULE_TO_PARAM } from '$lib/nav/pages';

	const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;
	const valid = (value: string | null): value is string => value !== null && ISO_DATE.test(value) && !Number.isNaN(Date.parse(value));

	/** The range in the address, or this week when it is missing or not a range. */
	const range = $derived.by((): DateRange => {
		const from = page.url.searchParams.get(SCHEDULE_FROM_PARAM);
		const to = page.url.searchParams.get(SCHEDULE_TO_PARAM);
		return valid(from) && valid(to) && from <= to ? { from, to } : presetRange('week')!;
	});
	const userId = $derived(page.params['id'] as string);
</script>

{#key `${userId}|${range.from}|${range.to}`}
	<PersonScheduleView {userId} {range} />
{/key}
