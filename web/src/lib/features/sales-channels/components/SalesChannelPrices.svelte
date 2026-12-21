<script lang="ts">
	import { untrack } from 'svelte';
	import { api } from '$lib/api';
	import type { SalesChannel, SalesChannelMenuPrice } from '$lib/api/types';
	import { userMessage } from '$lib/api/user-message';
	import Button from '$lib/components/button/Button.svelte';
	import Badge from '$lib/components/card/Badge.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import { toast } from '$lib/components/feedback/toast.svelte';
	import CheckRow from '$lib/components/form/CheckRow.svelte';
	import MoneyField from '$lib/components/form/MoneyField.svelte';
	import SelectField from '$lib/components/form/SelectField.svelte';
	import TextField from '$lib/components/form/TextField.svelte';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import type { Column } from '$lib/components/table/types';
	import { EMPTY_VALUE, formatRupiah, rupiahInput, rupiahValue } from '$lib/format/currency';
	import { format } from '$lib/text/format';
	import { salesChannelText } from '$lib/text/sales-channels';
	import { MARKUP_AMOUNT, MARKUP_PERCENT, ROUNDING_STEPS, previewPrice } from '../pricing';
	import { announcePricesSaved } from '../save-notice';

	let { channel, onsaved }: { channel: SalesChannel; onsaved: () => void } = $props();

	const MAX_PERCENT = 100;
	const MAX_AMOUNT = 1_000_000;
	const source = untrack(() => channel);
	const markupKinds = [
		{ value: MARKUP_AMOUNT, label: salesChannelText.markupAmountOption },
		{ value: MARKUP_PERCENT, label: salesChannelText.markupPercentOption }
	];
	const roundingSteps = ROUNDING_STEPS.map((step) => ({ value: String(step), label: step === 0 ? salesChannelText.roundingNone : format(salesChannelText.roundingStep, { amount: formatRupiah(step) }) }));

	type Row = SalesChannelMenuPrice & { typed: string };

	let markupKind = $state(source.price_markup_kind);
	let markupPercent = $state(String(source.price_markup_percent));
	let markupAmount = $state(rupiahInput(source.price_markup_amount));
	let rounding = $state(String(Number(source.price_rounding)));
	let allBranches = $state(false);
	let rows = $state<Row[]>([]);
	let loading = $state(true);
	let busy = $state(false);
	let error = $state('');
	let markupError = $state('');

	const markup = $derived({
		price_markup_kind: markupKind as 'percent' | 'amount',
		price_markup_percent: String(Number(markupPercent.replace(',', '.')) || 0),
		price_markup_amount: String(rupiahValue(markupAmount)),
		price_rounding: rounding
	});

	const autoOf = (row: Row): number => previewPrice(Number(row.branch_price), markup);
	// Harga yang diketik sama dengan harga otomatis dianggap otomatis, supaya ikut berubah bila kenaikannya diubah.
	const isCustom = (row: Row): boolean => row.typed !== '' && rupiahValue(row.typed) !== autoOf(row);

	const columns: Column<Row>[] = [
		{ key: 'menu', label: salesChannelText.menu, align: 'left', value: (row) => row.name },
		{ key: 'outlet', label: salesChannelText.branchPrice, value: (row) => formatRupiah(row.branch_price) },
		{ key: 'harga', label: format(salesChannelText.sourcePrice, { name: source.label }), value: (row) => formatRupiah(isCustom(row) ? rupiahValue(row.typed) : autoOf(row)) },
		{ key: 'status', label: salesChannelText.kind, align: 'left', value: (row) => (isCustom(row) ? salesChannelText.priceCustom : salesChannelText.priceAuto) }
	];

	async function load(): Promise<void> {
		loading = true;
		error = '';
		try {
			const found = await api.salesChannels.prices(source);
			rows = found.map((row) => ({ ...row, typed: row.custom_price === null || row.custom_price === undefined ? '' : rupiahInput(row.custom_price) }));
		} catch (failure) {
			error = userMessage(failure, salesChannelText.pricesLoadFailed);
		} finally {
			loading = false;
		}
	}

	$effect(() => {
		void untrack(() => load());
	});

	function fillAutomatically(): void {
		rows = rows.map((row) => ({ ...row, typed: '' }));
	}

	function checkedMarkup(): boolean {
		const percent = Number(markupPercent.replace(',', '.'));
		const invalid = markupKind === MARKUP_PERCENT ? !Number.isFinite(percent) || percent < 0 || percent > MAX_PERCENT : rupiahValue(markupAmount) > MAX_AMOUNT;
		markupError = invalid ? (markupKind === MARKUP_PERCENT ? salesChannelText.percentInvalid : salesChannelText.amountInvalid) : '';
		return !invalid;
	}

	async function save(): Promise<void> {
		if (busy || !checkedMarkup()) return;
		busy = true;
		error = '';
		try {
			const prices = rows.filter(isCustom).map((row) => ({ menu_id: row.menu_id, price: String(rupiahValue(row.typed)) }));
			const saved = await api.salesChannels.savePrices(source, { ...markup, prices, all_branches: allBranches });
			toast.show(format(salesChannelText.pricesSaved, { name: source.label }));
			announcePricesSaved(source.label, saved);
			onsaved();
			await load();
		} catch (failure) {
			error = userMessage(failure, salesChannelText.pricesSaveFailed);
		} finally {
			busy = false;
		}
	}
</script>

<Card flush>
	<CardHeader divided title={salesChannelText.pricesTitle} description={salesChannelText.pricesDescription} />
	<div class="flex flex-col gap-3 p-4">
		<div class="grid gap-2 tablet:grid-cols-3">
			<SelectField label={salesChannelText.markupKind} bind:value={markupKind} options={markupKinds} />
			{#if markupKind === MARKUP_AMOUNT}
				<MoneyField label={salesChannelText.markupAmount} bind:value={markupAmount} hint={salesChannelText.markupAmountHint} error={markupError} />
			{:else}
				<TextField label={salesChannelText.markupPercent} type="text" inputmode="decimal" bind:value={markupPercent} hint={salesChannelText.markupPercentHint} error={markupError} />
			{/if}
			<SelectField label={salesChannelText.rounding} bind:value={rounding} options={roundingSteps} />
		</div>
		<div>
			<Button label={salesChannelText.fillAutomatically} icon="wand" variant="tertiary" compact disabled={busy || loading} onclick={fillAutomatically} />
		</div>
	</div>
	{#if error}
		<div class="px-4 pb-3"><Banner tone="danger" icon="alert-triangle">{error}</Banner></div>
	{/if}
	{#if !loading && rows.length === 0 && !error}
		<Notice title={salesChannelText.pricesEmpty} text={salesChannelText.pricesDescription} />
	{:else}
		<DataTable {columns} {rows} rowKey={(row) => row.menu_id} trailing="status" {loading}>
			{#snippet cell(row, column)}
				{#if column.key === 'harga'}
					<MoneyField label={column.label} compact placeholder={String(autoOf(row))} bind:value={row.typed} disabled={busy} />
				{:else if column.key === 'status'}
					<Badge tone={isCustom(row) ? 'info' : 'neutral'}>{isCustom(row) ? salesChannelText.priceCustom : salesChannelText.priceAuto}</Badge>
				{:else}
					{column.value(row) || EMPTY_VALUE}
				{/if}
			{/snippet}
		</DataTable>
	{/if}
	<div class="flex flex-col gap-3 border-t border-brand-line p-4">
		<CheckRow label={salesChannelText.allBranches} hint={salesChannelText.pricesAllBranchesHint} checked={allBranches} onchange={() => (allBranches = !allBranches)} />
		<div>
			<Button label={salesChannelText.savePrices} icon="device-floppy" variant="primary" compact loading={busy} disabled={loading} onclick={() => void save()} />
		</div>
	</div>
</Card>
