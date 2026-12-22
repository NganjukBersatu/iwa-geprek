<script lang="ts">
	import { dynamicStyle } from '$lib/motion/actions';
	import { goto } from '$app/navigation';
	import { assignmentPath, attendancePath } from '$lib/nav/pages';
	import Badge from '$lib/components/card/Badge.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import ListSearch from '$lib/components/filter/ListSearch.svelte';
	import { noMatchText } from '$lib/components/filter/no-match';
	import Notice from '$lib/components/card/Notice.svelte';
	import Pager from '$lib/components/pager/Pager.svelte';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import { EMPTY_VALUE } from '$lib/format/currency';
	import type { AttendanceRecord } from '$lib/api/types';
	import { dayLabel, formatDayMonth } from '$lib/date/range';
	import { formatTime } from '$lib/format/datetime';
	import type { AttendanceListState } from '../attendance-list.svelte';
	import { attendanceColumns } from '../columns';
	import { STATUS_LABELS, STATUS_TONES } from '../labels';
	import { attendanceListText } from '$lib/text/attendance-list';
	import { controlText } from '$lib/text/controls';
	import { format } from '$lib/text/format';

	let { attendance }: { attendance: AttendanceListState } = $props();

	const columns = attendanceColumns;
	/** A shift nobody clocked has no record yet, so it opens its schedule, where attendance is marked. */
	const pathOf = (row: AttendanceRecord): string => (row.recorded ? attendancePath(row.id) : assignmentPath(row.id));
	/** One name per person on a phone, with that person's records under it in the order of the list. */
	const people = $derived.by(() => {
		const found = new Map<string, AttendanceRecord[]>();
		for (const row of attendance.items) found.set(row.user_id, [...(found.get(row.user_id) ?? []), row]);
		return [...found];
	});
</script>

<Card flush>
	<ListSearch value={attendance.search} placeholder={attendanceListText.searchPlaceholder} label={attendanceListText.search} onsearch={(query) => attendance.setSearch(query)} />
	{#if attendance.items.length === 0}
		<Notice text={noMatchText('catatan', attendance.search !== '', attendance.filters.count > 0) ?? attendanceListText.noRecords} />
	{:else}
		<DataTable sort={attendance.sort} {columns} rows={attendance.items} rowKey={(row) => row.id} loading={attendance.loading} trailing="status" onopen={(row) => void goto(pathOf(row))}>
			{#snippet first(row)}
				{@render person(row)}
			{/snippet}
			{#snippet phone()}
				<ul class="divide-y divide-brand-line">
					{#each people as [userId, records] (userId)}
						<li class="px-4 pt-3 pb-1">
							<p class="text-sm font-semibold text-slate-800 wrap-break-word">{@render person(records[0]!)}</p>
							<ul class="mt-1 divide-y divide-slate-100">
								{#each records as row (row.id)}
									<li>
										<a href={pathOf(row)} class="flex min-h-11 items-center gap-2 py-1.5 text-xs text-slate-600 active:bg-brand-page">
											<span class="w-18 shrink-0 font-semibold text-slate-700">{dayLabel(row.date).weekday} {formatDayMonth(row.date)}</span>
											<span class="flex min-w-0 flex-1 flex-wrap items-center gap-x-2">
												{@render code(row)}
												{#if row.clock_in_at}<span>{formatTime(row.clock_in_at)}{row.clock_out_at ? `–${formatTime(row.clock_out_at)}` : ''}</span>{/if}
												{#if row.late_minutes > 0}<span class="text-warning-700">{attendanceListText.late} {format(controlText.minutesCount, { count: row.late_minutes })}</span>{/if}
											</span>
											{@render status(row)}
											<i class="ti ti-chevron-right shrink-0 text-slate-400" aria-hidden="true"></i>
										</a>
									</li>
								{/each}
							</ul>
						</li>
					{/each}
				</ul>
			{/snippet}
			{#snippet cell(row, column)}
				{#if column.key === 'status'}
					{@render status(row)}
				{:else if column.key === 'kode'}
					{@render code(row)}
				{:else}
					{column.value(row)}
				{/if}
			{/snippet}
		</DataTable>
		<div class="border-t border-slate-100 px-4 pb-4 tablet:px-5">
			<Pager page={attendance.page} total={attendance.total} unit="catatan" disabled={attendance.loading} onchange={(page) => attendance.setPage(page)} />
		</div>
	{/if}
</Card>

{#snippet person(row: AttendanceRecord)}
	<span class="block">{row.name || row.username}</span>
	<span class="block text-xs font-normal text-slate-500">@{row.username}{row.role_name ? ` · ${row.role_name}` : ''}</span>
{/snippet}

{#snippet status(row: AttendanceRecord)}
	<span class="inline-flex flex-wrap items-center gap-1">
		<Badge tone={STATUS_TONES[row.status]}>{STATUS_LABELS[row.status]}</Badge>
		{#if row.auto_closed}<Badge tone="neutral" title={attendanceListText.autoClosedHint}>{attendanceListText.autoClosed}</Badge>{/if}
	</span>
{/snippet}

{#snippet code(row: AttendanceRecord)}
	{#if row.shift_code}
		<span class="inline-flex items-center gap-1.5"><span class="size-2.5 rounded-full bg-slate-300" use:dynamicStyle={{ 'background-color': row.shift_code_color }}></span>{row.shift_code}</span>
	{:else}
		{EMPTY_VALUE}
	{/if}
{/snippet}
