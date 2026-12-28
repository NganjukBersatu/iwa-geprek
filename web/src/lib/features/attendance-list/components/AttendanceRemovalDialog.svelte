<script lang="ts">
	import { SvelteSet } from 'svelte/reactivity';
	import { api } from '$lib/api';
	import type { AttendanceRemovalCounts, AttendanceRemovalPerson } from '$lib/api/types';
	import { userMessage } from '$lib/api/user-message';
	import { access } from '$lib/auth/access.svelte';
	import Button from '$lib/components/button/Button.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import ConfirmDialog from '$lib/components/dialog/ConfirmDialog.svelte';
	import Modal from '$lib/components/dialog/Modal.svelte';
	import { toast } from '$lib/components/feedback/toast.svelte';
	import BranchField from '$lib/components/form/BranchField.svelte';
	import TextField from '$lib/components/form/TextField.svelte';
	import RichText from '$lib/components/text/RichText.svelte';
	import { formatRange, todayIso } from '$lib/date/range';
	import { actionText } from '$lib/text/actions';
	import { attendanceRemovalText as text } from '$lib/text/attendance-removal';
	import { format } from '$lib/text/format';

	/** Pick dates and people, read what would go, confirm once; the server removes it all in one transaction. */
	let { onclose, onremoved }: { onclose: () => void; onremoved: () => void } = $props();

	const canArrange = access.allows('arrange_schedule');

	let branch = $state('');
	let from = $state('');
	let to = $state('');
	/** Null until the range has been read; another range or branch reads again. */
	let found = $state<AttendanceRemovalPerson[] | null>(null);
	const picked = new SvelteSet<string>();
	let includeSchedules = $state(canArrange);
	let stopRepeating = $state(true);
	let confirming = $state(false);
	let busy = $state(false);
	let error = $state('');

	const span = $derived({ start: from, end: to, outlet_id: branch || null });
	$effect(() => {
		void span;
		found = null;
		picked.clear();
		error = '';
	});

	/** Without the schedules, a person with no record holds nothing to remove. */
	const listed = $derived((found ?? []).filter((person) => includeSchedules || person.records > 0));
	const chosen = $derived(listed.filter((person) => picked.has(person.user_id)));
	const everyone = $derived(listed.length > 0 && chosen.length === listed.length);
	const total = (read: (person: AttendanceRemovalPerson) => number): number => chosen.reduce((sum, person) => sum + read(person), 0);
	const counts = $derived<AttendanceRemovalCounts>({
		records: total((person) => person.records),
		schedules: includeSchedules ? total((person) => person.schedules) : 0,
		days_off: includeSchedules ? total((person) => person.days_off) : 0
	});
	const clocked = $derived(total((person) => person.clocked));
	/** Only a range that reaches today or later can be refilled by a weekly schedule. */
	const repeating = $derived(includeSchedules && to >= todayIso() ? chosen.filter((person) => person.repeats).map((person) => person.name) : []);
	const stopping = $derived(stopRepeating && repeating.length > 0);
	const summary = $derived({
		people: chosen.length,
		days: total((person) => (includeSchedules ? person.days : person.record_days)),
		range: from && to ? formatRange({ from, to }) : '',
		records: counts.records,
		schedules: counts.schedules,
		daysOff: counts.days_off
	});

	async function read(): Promise<void> {
		if (busy) return;
		busy = true;
		error = '';
		try {
			found = await api.attendance.previewRemoval(span);
			picked.clear();
		} catch (cause) {
			error = userMessage(cause, text.loadFailed);
		} finally {
			busy = false;
		}
	}

	function toggle(id: string): void {
		if (!picked.delete(id)) picked.add(id);
	}

	function toggleEveryone(): void {
		if (everyone) picked.clear();
		else listed.forEach((person) => picked.add(person.user_id));
	}

	async function remove(): Promise<void> {
		if (busy) return;
		busy = true;
		error = '';
		try {
			const removed = await api.attendance.removeRange({ ...span, user_ids: chosen.map((person) => person.user_id), include_schedules: includeSchedules, stop_repeating: stopping, expected: counts });
			toast.show(format(text.removed, { records: removed.records, schedules: removed.schedules, daysOff: removed.days_off }));
			onremoved();
			onclose();
		} catch (cause) {
			const message = userMessage(cause, text.removeFailed);
			confirming = false;
			busy = false;
			// Ringkasan dibaca ulang, karena penolakan biasanya berarti datanya sudah berubah.
			await read();
			error = message;
		} finally {
			busy = false;
		}
	}
</script>

{#snippet check(label: string, on: boolean, onclick: () => void, note?: string)}
	<button type="button" role="checkbox" aria-checked={on} disabled={busy} {onclick} class="flex min-h-11 w-full items-center gap-3 px-1 py-1 text-left text-sm">
		<i class="ti {on ? 'ti-square-check text-brand' : 'ti-square text-slate-400'} shrink-0 text-xl" aria-hidden="true"></i>
		<span class="min-w-0 flex-1 wrap-break-word {on ? 'font-semibold text-brand-ink' : 'text-slate-700'}">{label}{#if note}<span class="block text-xs font-normal text-slate-500">{note}</span>{/if}</span>
	</button>
{/snippet}

<Modal open size="sm" title={text.title} description={text.hint} {busy} {onclose}>
	<div class="flex flex-col gap-3">
		<BranchField bind:value={branch} everyLabel={text.allBranches} disabled={busy} />
		<div class="grid grid-cols-2 gap-3">
			<TextField label={text.from} type="date" bind:value={from} disabled={busy} />
			<TextField label={text.to} type="date" bind:value={to} disabled={busy} />
		</div>
		<Button class="max-tablet:h-11!" label={text.show} icon="search" loading={busy && !confirming} disabled={busy || !from || !to} onclick={() => void read()} />
		{#if found}
			{#if canArrange}
				{@render check(text.includeSchedules, includeSchedules, () => (includeSchedules = !includeSchedules), text.includeNote)}
			{/if}
			{#if listed.length === 0}
				<Notice text={text.nothing} />
			{:else}
				<div class="border-t border-slate-100 pt-2">
					{@render check(format(text.everyPerson, { count: listed.length }), everyone, toggleEveryone)}
					<ul class="divide-y divide-slate-100 border-t border-slate-100">
						{#each listed as person (person.user_id)}
							<li>{@render check(person.name, picked.has(person.user_id), () => toggle(person.user_id), format(text.personLine, { records: person.records, schedules: person.schedules, daysOff: person.days_off }))}</li>
						{/each}
					</ul>
				</div>
			{/if}
			{#if chosen.length > 0}
				<Banner tone="warning" icon="alert-triangle" title={text.summaryTitle}>
					<RichText template={text.summary} values={summary} />
					{#if clocked > 0}<span class="mt-1 block">{format(text.clocked, { count: clocked })}</span>{/if}
				</Banner>
				{#if repeating.length > 0}
					{@render check(format(text.stopRepeating, { names: repeating.join(', ') }), stopRepeating, () => (stopRepeating = !stopRepeating), text.stopRepeatingNote)}
				{/if}
			{/if}
		{/if}
		{#if error}<Banner tone="danger" icon="alert-triangle">{error}</Banner>{/if}
	</div>
	{#snippet footer()}
		<Button class="max-tablet:h-11!" label={actionText.cancel} disabled={busy} onclick={onclose} />
		<Button class="max-tablet:h-11!" label={chosen.length > 0 ? text.remove : text.pickPeople} variant="danger" disabled={busy || counts.records + counts.schedules + counts.days_off === 0} onclick={() => (confirming = true)} />
	{/snippet}
</Modal>

<ConfirmDialog open={confirming} title={text.confirmTitle} confirmLabel={text.confirmLabel} danger {busy} onconfirm={() => void remove()} oncancel={() => (confirming = false)}>
	<p><RichText template={text.summary} values={summary} /></p>
	{#if stopping}<p class="mt-2">{format(text.stopRepeatingDone, { names: repeating.join(', ') })}</p>{/if}
	<p class="mt-2">{text.confirmNote}</p>
</ConfirmDialog>
