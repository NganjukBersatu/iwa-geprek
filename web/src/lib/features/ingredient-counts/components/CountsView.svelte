<script lang="ts">
	import ButtonRow from '$lib/components/button/ButtonRow.svelte';
	import { controlText } from '$lib/text/controls';
	import { onMount, tick } from 'svelte';
	import { goto } from '$app/navigation';
	import Button from '$lib/components/button/Button.svelte';
	import Badge from '$lib/components/card/Badge.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import ConfirmDialog from '$lib/components/dialog/ConfirmDialog.svelte';
	import BranchField from '$lib/components/form/BranchField.svelte';
	import TextArea from '$lib/components/form/TextArea.svelte';
	import TextField from '$lib/components/form/TextField.svelte';
	import { pageOf } from '$lib/components/pager/page-of';
	import Pager from '$lib/components/pager/Pager.svelte';
	import { withBranchColumn } from '$lib/components/table/branch-column';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import { formatDate } from '$lib/date/range';
	import { frame } from '$lib/motion/spotlight';
	import { ingredientCountPath } from '$lib/nav/pages';
	import CountDifference from './CountDifference.svelte';
	import CountStatus from './CountStatus.svelte';
	import { EMPTY_VALUE, formatNumber } from '$lib/format/currency';
	import type { IngredientCount } from '$lib/api/types';
	import { NOTE_MAX_LENGTH, type IngredientCountsState } from '../ingredient-counts.svelte';
	import { editingColumns, historyColumns, sheetColumns } from '../columns';
	import { termText } from '$lib/text/terms';
	import { ingredientCountText } from '$lib/text/ingredient-counts';
	import { format } from '$lib/text/format';

	let { counts }: { counts: IngredientCountsState } = $props();

	let sheet = $state<HTMLElement>();

	/** Membawa pengguna ke kolom jumlah fisik: semua isian yang terlihat disorot sesaat dan kursor masuk ke isian pertama. */
	function pointToCounted(): void {
		const cells = [...(sheet?.querySelectorAll<HTMLElement>('[data-counted]') ?? [])].filter((cell) => cell.offsetParent !== null);
		const first = cells.at(0);
		if (!first) return;
		frame(first, 'center');
		for (const cell of cells.slice(1)) frame(cell, null);
		first.querySelector('input')?.focus({ preventScroll: true });
	}

	const shownHistoryColumns = $derived(withBranchColumn(historyColumns, counts.filters.allBranches));
	const rows = $derived(counts.sheet?.rows ?? []);
	let page = $state(1);
	const shown = $derived(pageOf(rows, page));
	const editing = $derived(counts.canCount && counts.editing);
	const columns = $derived(editing ? editingColumns : sheetColumns);
	const since = $derived(counts.items.some((count) => count.outlet_id === counts.branch) && counts.sheet ? format(ingredientCountText.sinceLast, { day: formatDate(counts.sheet.start) }) : ingredientCountText.sinceStart);

	/** Leaving the screen saves what was typed in the last moment. */
	onMount(() => () => void counts.flush());

	function open(row: IngredientCount): void {
		void goto(ingredientCountPath(row.id));
	}
</script>

{#if counts.actionError && !counts.closing}
	<Banner tone="danger" icon="alert-triangle">{counts.actionError}</Banner>
{/if}

{#if !counts.branch}
	<Card flush>
		<CardHeader divided title={ingredientCountText.sheetTitle} description={ingredientCountText.chooseBranch} />
		<div class="px-4 py-4 tablet:max-w-sm tablet:px-5"><BranchField bind:value={counts.sheetBranch} onchange={() => counts.changeSheetBranch()} /></div>
	</Card>
{:else if counts.sheet}
	<Card flush>
		<CardHeader divided title={ingredientCountText.sheetTitle} description={`${since} ${editing ? ingredientCountText.editingDescription : counts.canCount ? ingredientCountText.sheetDescription : ingredientCountText.readerDescription}`} />

		{#if counts.filters.allBranches}
			<div class="px-4 pt-4 tablet:max-w-sm tablet:px-5"><BranchField bind:value={counts.sheetBranch} onchange={() => counts.changeSheetBranch()} /></div>
		{/if}
		{#if rows.length === 0}
			<Notice text={controlText.noIngredients} />
		{:else}
			<div bind:this={sheet} class="contents">
				<DataTable sort={counts.sheetSort} {columns} rows={shown.rows} rowKey={(row) => row.ingredient_id} loading={counts.loading} trailing="status">
					{#snippet cell(row, column)}
						{#if column.key === 'real'}
							<div class="ml-auto flex items-center justify-end gap-2">
								<div class="w-24 rounded-lg" data-counted>
								<TextField
									compact
									label={format(controlText.countedOf, { name: row.name })}
									inputmode="decimal"
									placeholder={EMPTY_VALUE}
									bind:value={() => counts.counted[row.ingredient_id] ?? '', (typed) => counts.type(row.ingredient_id, typed)}
									/>
								</div>
								<span class="text-xs text-slate-500">{row.unit}</span>
							</div>
						{:else if column.key === 'selisih'}
							<CountDifference difference={counts.difference(row.ingredient_id, row.closing_stock)} unit={row.unit} indirect={row.indirect} />
						{:else if column.key === 'status'}
							<CountStatus difference={counts.difference(row.ingredient_id, row.closing_stock)} closing={row.closing_stock} indirect={row.indirect} />
						{:else}
							{column.value(row)}
						{/if}
					{/snippet}
				</DataTable>
			</div>
			<div class="border-t border-slate-100 px-4 pb-4 tablet:px-5">
				<Pager page={shown.page} total={rows.length} unit="bahan" disabled={counts.loading} onchange={(next) => (page = next)} />
			</div>
			{#if counts.canCount}
				<div class="flex flex-col gap-3 border-t border-slate-100 px-4 py-4 tablet:px-5">
					<TextArea label={termText.note} bind:value={counts.note} rows={4} maxlength={NOTE_MAX_LENGTH} placeholder={ingredientCountText.noteExample} />
					{#if counts.problem}<p class="rounded-lg border border-danger-200 bg-danger-50 px-3 py-2 text-xs text-danger-700" role="alert">{counts.problem}</p>{/if}
					<ButtonRow>
						{#if editing}
							<Button label={ingredientCountText.stopEditing} icon="check" variant="primary" onclick={() => counts.finishEditing()} />
							<Button label={ingredientCountText.cancelEditing} icon="x" variant="dangerOutline" onclick={() => counts.cancelEditing()} />
						{:else}
							<Button
								label={ingredientCountText.saveCount}
								icon="device-floppy"
								variant="primary"
								disabled={counts.busy}
								onclick={() => {
									if (!counts.askClose()) void tick().then(pointToCounted);
								}}
							/>
						{/if}
					</ButtonRow>
					<div class="flex flex-wrap items-center gap-x-3 gap-y-1">
						<span class="text-xs text-slate-500">{format(ingredientCountText.ingredientsCount, { count: formatNumber(counts.filled, 0) })}</span>
						<span class="text-xs {counts.draftProblem ? 'text-danger-700' : 'text-slate-500'}" role={counts.draftProblem ? 'alert' : 'status'}>{counts.draftProblem || (counts.draftSavedAt ? format(ingredientCountText.draftSavedAt, { time: counts.draftSavedAt }) : ingredientCountText.draftAuto)}</span>
					</div>
				</div>
			{/if}
		{/if}
	</Card>
{/if}

<Card flush>
	<CardHeader divided title={ingredientCountText.historyTitle} description={ingredientCountText.historyDescription} />
	{#if counts.items.length === 0}
		<Notice text={ingredientCountText.noCounts} />
	{:else}
		<DataTable sort={counts.historySort} columns={shownHistoryColumns} rows={counts.items} rowKey={(row) => row.id} loading={counts.loading} trailing="catatan" onopen={open}>
			{#snippet cell(row, column)}
				{#if column.key === 'sumber'}
					<Badge tone="neutral">{column.value(row)}</Badge>
				{:else if column.key === 'catatan'}
					<!-- Catatan panjang dipotong satu baris supaya baris riwayat rapi; teks lengkap ada di tooltip dan halaman rinciannya. -->
					<span class="block max-w-xs truncate" title={row.note ?? undefined}>{column.value(row)}</span>
				{:else}
					{column.value(row)}
				{/if}
			{/snippet}
		</DataTable>
	{/if}
</Card>

<ConfirmDialog
	open={counts.closing}
	title={ingredientCountText.saveCount}
	confirmLabel={ingredientCountText.confirmSave}
	busy={counts.busy}
	error={counts.actionError}
	onconfirm={() => void counts.close()}
	oncancel={() => counts.closeDialogs()}
>
	<p>{format(ingredientCountText.saveNote, { count: formatNumber(counts.filled, 0), untouched: formatNumber(Math.max(0, rows.length - counts.filled), 0) })}</p>
</ConfirmDialog>
