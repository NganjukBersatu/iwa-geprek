<script lang="ts">
	import ButtonRow from '$lib/components/button/ButtonRow.svelte';
	import type { LeaveRequest, LeaveStatus } from '$lib/api/types';
	import DeleteButton from '$lib/components/button/DeleteButton.svelte';
	import Button from '$lib/components/button/Button.svelte';
	import Badge from '$lib/components/card/Badge.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import ListSearch from '$lib/components/filter/ListSearch.svelte';
	import Skeleton from '$lib/components/skeleton/Skeleton.svelte';
	import SkeletonList from '$lib/components/skeleton/SkeletonList.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import type { Tone } from '$lib/components/card/tone';
	import ConfirmDialog from '$lib/components/dialog/ConfirmDialog.svelte';
	import Pager from '$lib/components/pager/Pager.svelte';
	import { formatDayMonth } from '$lib/date/range';
	import { LEAVE_STATUS_LABELS, type LeaveRequestsState } from '../leave-requests.svelte';
	import RichText from '$lib/components/text/RichText.svelte';
	import { termText } from '$lib/text/terms';
	import { leaveRequestText } from '$lib/text/leave-requests';
	import { format } from '$lib/text/format';

	let { leave }: { leave: LeaveRequestsState } = $props();

	/** The decided request whose buttons are shown; a waiting one always shows its own. */
	let changing = $state<string | null>(null);
	const decide = async (item: LeaveRequest, approved: boolean) => {
		await leave.decide(item, approved);
		changing = null;
	};
	const tone: Record<LeaveStatus, Tone> = { menunggu: 'warning', disetujui: 'success', ditolak: 'danger' };
	const typeLabel = { izin: leaveRequestText.leave, sakit: termText.sick } as const;
	const period = (start: string, end: string) => (start === end ? formatDayMonth(start) : `${formatDayMonth(start)} – ${formatDayMonth(end)}`);
</script>

<Card flush>
	<ListSearch value={leave.search} placeholder={leaveRequestText.searchPlaceholder} label={leaveRequestText.search} onsearch={(query) => leave.setSearch(query)} />

	{#if leave.error}
		<div class="p-4"><Banner tone="danger" icon="alert-triangle" title={leaveRequestText.loadFailedTitle}>{leave.error}</Banner></div>
	{:else if leave.loading && leave.items.length === 0}
		<SkeletonList rows={4} label={leaveRequestText.loading} />
	{:else if leave.items.length === 0}
		<Notice text={leave.search ? leaveRequestText.noMatch : leaveRequestText.noRequests} />
	{:else}
		{#if leave.loading}<Skeleton class="h-1 w-full rounded-none" />{/if}
		<ul class="divide-y divide-slate-100">
			{#each leave.items as item, index (item.id)}
				{@const samePerson = leave.items[index - 1]?.username === item.username}
				<li class="flex flex-col gap-3 px-4 py-3 tablet:flex-row tablet:items-center tablet:justify-between tablet:px-5">
					<div class="min-w-0">
						<!-- Di HP nama tidak diulang untuk pengajuan berikutnya dari orang yang sama. -->
						<p class="text-sm font-semibold text-slate-800 {samePerson ? 'max-tablet:sr-only' : ''}">{item.name || item.username} <span class="text-xs font-normal text-slate-500">· {item.role_name}</span></p>
						<div class="flex items-center justify-between gap-3 tablet:justify-start">
							<p class="text-xs font-semibold text-slate-700">{typeLabel[item.type]} · {period(item.start_date, item.end_date)}</p>
							<span class="shrink-0"><Badge tone={tone[item.status]}>{LEAVE_STATUS_LABELS[item.status]}</Badge></span>
						</div>
						<p class="break-words text-xs text-slate-500">{item.reason}</p>
						{#if item.attachment_url}
							<a href={item.attachment_url} target="_blank" rel="noopener" class="inline-flex items-center gap-1 text-xs font-semibold text-brand hover:underline"><i class="ti ti-paperclip" aria-hidden="true"></i>{leaveRequestText.viewAttachment}</a>
						{:else if item.attachment_link}
							<a href={item.attachment_link} target="_blank" rel="noopener" class="inline-flex items-center gap-1 text-xs font-semibold text-brand hover:underline"><i class="ti ti-link" aria-hidden="true"></i>{leaveRequestText.attachmentLink}</a>
						{/if}
						{#if item.status !== 'menunggu'}
							<p class="flex flex-wrap items-center gap-x-2 text-xs text-slate-500">
								{#if item.decided_by}{format(leaveRequestText.decidedBy, { name: item.decided_by })}{/if}
								<button type="button" aria-expanded={changing === item.id} class="-my-3 min-h-11 font-semibold text-brand" onclick={() => (changing = changing === item.id ? null : item.id)}>{changing === item.id ? leaveRequestText.keepDecision : leaveRequestText.changeDecision}</button>
							</p>
						{/if}
					</div>
					{#if item.status === 'menunggu' || changing === item.id}
					<ButtonRow class="tablet:shrink-0">
						{#if item.status !== 'ditolak'}
							<Button label={leaveRequestText.reject} icon="x" variant="dangerSoft" small disabled={leave.busyId === item.id} onclick={() => void decide(item, false)} />
						{/if}
						{#if item.status !== 'disetujui'}
							<Button label={leaveRequestText.approve} icon="check" variant="primary" small disabled={leave.busyId === item.id} onclick={() => void decide(item, true)} />
						{/if}
						<DeleteButton small disabled={leave.busyId === item.id} onclick={() => leave.askRemove(item)} />
					</ButtonRow>
					{/if}
				</li>
			{/each}
		</ul>
		<div class="border-t border-slate-100 px-4 pb-4 tablet:px-5">
			<Pager page={leave.page} total={leave.total} unit="pengajuan" disabled={leave.loading} onchange={(page) => leave.setPage(page)} />
		</div>
	{/if}
</Card>

<ConfirmDialog open={leave.removing !== null} title={leaveRequestText.removeTitle} confirmLabel="Hapus" danger busy={leave.busy} error={leave.actionError} onconfirm={() => void leave.confirmRemove()} oncancel={() => leave.closeDialogs()}>
	{#if leave.removing}
		{@const item = leave.removing}
		<RichText template={item.status === 'disetujui' ? leaveRequestText.removeApprovedNote : leaveRequestText.removeNote} values={{ type: typeLabel[item.type], name: item.name || item.username, period: period(item.start_date, item.end_date) }} />
	{/if}
</ConfirmDialog>
