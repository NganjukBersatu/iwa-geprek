<script lang="ts">
	import Button from '$lib/components/button/Button.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import { formatDate, formatRange } from '$lib/date/range';
	import { formatNumber } from '$lib/format/currency';
	import { PAGES } from '$lib/nav/pages';
	import { format } from '$lib/text/format';
	import { ingredientCountText } from '$lib/text/ingredient-counts';
	import type { CountHistoryRow } from '../columns';
	import type { IngredientCountsState } from '../ingredient-counts.svelte';

	/** Seluruh cara opname tampil sejak awal; keadaan dan tombol menyusul di langkah yang sedang dikerjakan. */
	let { counts, onopen, oncount }: { counts: IngredientCountsState; onopen: (row: CountHistoryRow) => void; oncount: () => void } = $props();

	const text = ingredientCountText.flow;

	type Action = { label: string; href?: string; run?: () => void };
	type Step = { title: string; how: string; status?: string; done: boolean; actions: Action[] };

	const running = $derived(counts.historyRows.filter((row) => row.state === 'running' && (!counts.branch || row.outlet_id === counts.branch)));
	// Lembar dianggap terbuka hanya bila rentangnya mulai di awal periode berjalan, bukan sisa filter lama.
	const range = $derived(counts.sheet && !counts.settled && running.some((row) => row.start === counts.query.range?.from) ? counts.query.range : null);
	const closed = $derived(!range && running.length === 0);

	const steps = $derived.by((): Step[] => {
		const opening = range ? counts.openingStatus : null;
		const sessions = range ? (counts.openSessions ?? 0) : 0;
		const total = counts.sheet?.rows.length ?? 0;
		const openActions = running.map((row) => ({
			label: running.length > 1 ? format(text.openBranch, { branch: row.outlet_name }) : text.openAction,
			run: () => onopen(row)
		}));
		return [
			{ title: text.openTitle, how: text.openHow, status: range ? format(text.periodStatus, { range: formatRange(range) }) : undefined, done: range !== null, actions: openActions },
			{
				title: text.openingTitle,
				how: text.openingHow,
				status: opening ? format(text.openingStatus, { filled: formatNumber(opening.filled, 0), total: formatNumber(opening.total, 0) }) : undefined,
				done: opening !== null && opening.filled >= opening.total,
				actions: [{ label: ingredientCountText.fillOpening, run: () => counts.openOpening() }]
			},
			{
				title: text.sessionsTitle,
				how: text.sessionsHow,
				status: range ? (sessions > 0 ? format(text.sessionsOpen, { count: formatNumber(sessions, 0) }) : text.sessionsClear) : undefined,
				done: range !== null && sessions === 0,
				actions: [{ label: ingredientCountText.openSessionHistory, href: PAGES.sessionHistory.path }]
			},
			{
				title: text.countTitle,
				how: text.countHow,
				status: range ? format(text.countStatus, { filled: formatNumber(counts.filled, 0), total: formatNumber(total, 0) }) : undefined,
				done: range !== null && counts.filled > 0,
				actions: [{ label: text.countAction, run: oncount }]
			},
			{ title: text.closeTitle, how: text.closeHow, done: false, actions: [{ label: ingredientCountText.closePeriod, run: () => void counts.askClose() }] }
		];
	});

	// Selama lembar belum terbuka, yang dikerjakan selalu langkah pertama.
	const current = $derived(range ? steps.findIndex((step) => !step.done) : 0);
</script>

<Card flush>
	<CardHeader divided title={text.title} description={closed ? text.closedDetail : text.description} />
	<ol class="flex flex-col divide-y divide-slate-100">
		{#each steps as step, at (step.title)}
			{@const active = !closed && at === current}
			<li data-tour="opname-{at + 1}" class="flex flex-col gap-3 px-4 py-3 tablet:flex-row tablet:items-center tablet:px-5" aria-current={active ? 'step' : undefined}>
				<span class="flex min-w-0 flex-1 items-start gap-3">
					<span class="flex size-8 shrink-0 items-center justify-center rounded-full text-sm font-semibold {step.done ? 'bg-success-50 text-success-700' : active ? 'bg-brand text-brand-on' : 'bg-brand-soft text-brand-muted'}">
						{#if step.done}<i class="ti ti-check" aria-label={text.done}></i>{:else}{at + 1}{/if}
					</span>
					<span class="min-w-0">
						<span class="block text-sm font-semibold text-slate-800">{step.title}</span>
						<span class="block text-xs text-slate-500">{step.how}</span>
						{#if step.status}<span class="block text-xs font-semibold text-slate-800">{step.status}</span>{/if}
					</span>
				</span>
				{#if active}
					<span class="flex flex-wrap gap-2">
						{#each step.actions as action (action.label)}
							<Button label={action.label} href={action.href} variant="primary" compact disabled={counts.busy} onclick={action.run} />
						{/each}
					</span>
				{/if}
			</li>
		{/each}
	</ol>
</Card>
