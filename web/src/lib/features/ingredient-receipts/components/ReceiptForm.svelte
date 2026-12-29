<script lang="ts">
	import { api } from '$lib/api';
	import type { Ingredient, IngredientMovement, IngredientMovementUpdate, IngredientReceiptLines } from '$lib/api/types';
	import Button from '$lib/components/button/Button.svelte';
	import CancelButton from '$lib/components/button/CancelButton.svelte';
	import IconButton from '$lib/components/button/IconButton.svelte';
	import SaveButton from '$lib/components/button/SaveButton.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import BranchField from '$lib/components/form/BranchField.svelte';
	import FormPage from '$lib/components/form/FormPage.svelte';
	import FormSection from '$lib/components/form/FormSection.svelte';
	import PhotoField from '$lib/components/form/PhotoField.svelte';
	import TextArea from '$lib/components/form/TextArea.svelte';
	import TextField from '$lib/components/form/TextField.svelte';
	import { FieldErrors, focusRefused } from '$lib/components/form/field-errors.svelte';
	import { todayIso } from '$lib/date/range';
	import { formatNumber, formatRupiah } from '$lib/format/currency';
	import { numberInput, parseNumber } from '$lib/format/number';
	import { PAGES, receiptPath } from '$lib/nav/pages';
	import { actionText } from '$lib/text/actions';
	import { controlText } from '$lib/text/controls';
	import { format } from '$lib/text/format';
	import { ingredientReceiptText as text } from '$lib/text/ingredient-receipts';
	import { termText } from '$lib/text/terms';
	import { untrack } from 'svelte';
	import IngredientPicker from '../../ingredients/components/IngredientPicker.svelte';

	const MAX_LINES = 20;

	type Line = { key: number; supplier: string; qty: string; price: string; date: string };

	let {
		movement,
		busy,
		error,
		fieldErrors = {},
		onsave,
		onclose
	}: {
		movement: IngredientMovement | null;
		busy: boolean;
		error: string;
		/** What the server refused, by field name, shown under the field itself. */
		fieldErrors?: Record<string, string>;
		onsave: (body: IngredientReceiptLines | IngredientMovementUpdate, proof: File | null, outletId: string) => void;
		onclose: () => void;
	} = $props();

	const current = untrack(() => movement);
	const trail = [
		{ label: PAGES.ingredientReceipts.label, href: PAGES.ingredientReceipts.path },
		...(current ? [{ label: current.ingredient_name, href: receiptPath(current.id) }, { label: actionText.edit }] : [{ label: text.recordReceipt }])
	];
	const savedPrice = current?.unit_price == null ? '' : numberInput(current.unit_price);

	let nextKey = 1;
	let lines = $state<Line[]>([
		{
			key: 0,
			supplier: current?.supplier_name ?? '',
			qty: current ? numberInput(Math.abs(Number(current.qty))) : '',
			price: savedPrice,
			date: current ? (current.purchase_date ?? '') : todayIso()
		}
	]);
	let ingredient = $state('');
	let picked = $state<Ingredient | null>(null);
	let note = $state(current?.note ?? '');
	let proof = $state<File | null>(null);
	let outletId = $state('');
	let suppliers = $state<string[]>([]);

	const unit = $derived(current?.unit || picked?.unit || '');
	const errors = new FieldErrors(
		() => ({
			outlet_id: termText.branch,
			ingredient_id: termText.ingredient,
			...Object.fromEntries(lines.flatMap((line) => [[`qty${line.key}`, text.stockIn], [`price${line.key}`, text.unitPrice], [`supplier${line.key}`, text.supplier]])),
			note: termText.note
		}),
		() => fieldErrors
	);

	// Jumlah dalam seperseribu satuan dan harga dalam sen, supaya pecahan tidak menggeser rupiah.
	function lineTotal(line: Line): number | null {
		const qty = parseNumber(line.qty);
		const price = parseNumber(line.price);
		if (qty === null || qty <= 0 || price === null || price < 0) return null;
		return (Math.round(qty * 1000) * Math.round(price * 100)) / 100_000;
	}

	const summary = $derived.by(() => {
		const priced = lines.flatMap((line) => {
			const total = lineTotal(line);
			return total === null ? [] : [{ total, qty: parseNumber(line.qty) ?? 0 }];
		});
		const qty = priced.reduce((sum, line) => sum + line.qty, 0);
		if (priced.length < 2 || qty <= 0) return null;
		const total = priced.reduce((sum, line) => sum + line.total, 0);
		return { qty: `${formatNumber(qty)} ${unit}`, total: formatRupiah(total), average: formatNumber(total / qty, 2) };
	});

	// A refusal from the server puts the cursor in the first refused box.
	$effect(() => {
		if (Object.keys(fieldErrors).length > 0) void focusRefused();
	});

	// Daftar saran saja: bila gagal dimuat, nama tetap bisa diketik.
	$effect(() => {
		const branch = current?.outlet_id ?? outletId;
		suppliers = [];
		if (!branch) return;
		api.ingredientMovements.suppliers(branch).then(
			(names) => (suppliers = names),
			() => (suppliers = [])
		);
	});

	function addLine(): void {
		lines.push({ key: nextKey++, supplier: '', qty: '', price: '', date: todayIso() });
	}

	// Harga satuan bahan bisa pecahan (per gram atau ml), paling banyak dua angka di belakang koma.
	function priceRefused(value: string): boolean {
		if (value.trim() === '') return false;
		const price = parseNumber(value);
		return price === null || price < 0 || Math.abs(price * 100 - Math.round(price * 100)) > 1e-6;
	}

	function submit(): void {
		const found: Record<string, string> = {};
		if (!current && !outletId) found.outlet_id = text.branchRequired;
		if (!current && outletId && !ingredient) found.ingredient_id = text.ingredientRequired;
		for (const line of lines) {
			const qty = parseNumber(line.qty);
			if (qty === null || qty <= 0) found[`qty${line.key}`] = text.quantityInvalid;
			if (priceRefused(line.price)) found[`price${line.key}`] = text.priceInvalid;
			if (!line.supplier.trim()) found[`supplier${line.key}`] = text.supplierRequired;
		}
		if (!errors.check(found)) return;

		const bought = lines.map((line) => ({ qty: String(parseNumber(line.qty)), supplier_name: line.supplier.trim(), unit_price: line.price.trim() === '' ? null : String(parseNumber(line.price)), purchase_date: line.date || null }));
		if (!current) return onsave({ ingredient_id: ingredient, note: note.trim() || null, lines: bought }, proof, outletId);
		const first = bought[0];
		if (!first) return;
		// Harga yang tidak diubah tidak dikirim, supaya tidak dianggap pembelian baru.
		const { unit_price, ...rest } = first;
		onsave({ ...rest, note: note.trim() || null, ...(lines[0]?.price === savedPrice ? {} : { unit_price }) }, proof, current.outlet_id);
	}
</script>

<FormPage title={current ? format(controlText.editName, { name: current.ingredient_name }) : text.recordReceipt} description={text.formDescription} stacked {trail} {busy} {onclose}>
	<FormSection icon="package" title={text.receipt} description={text.ingredientSectionDescription}>
		{#if !current}
			<div class="grid gap-2 tablet:grid-cols-2">
				<BranchField bind:value={outletId} error={errors.get('outlet_id')} />
				{#if outletId}
					<div class="flex flex-col gap-1" tabindex="-1" aria-invalid={errors.get('ingredient_id') ? true : undefined}>
						<IngredientPicker bind:value={ingredient} bind:picked {outletId} />
						{#if errors.get('ingredient_id')}<p class="text-xs text-danger-700" role="alert">{errors.get('ingredient_id')}</p>{/if}
					</div>
				{/if}
			</div>
		{/if}
		{#each lines as line, at (line.key)}
			{@const total = lineTotal(line)}
			<fieldset class="flex flex-col gap-2 {current ? '' : 'rounded-lg border border-brand-line p-3'}">
				{#if !current}
					<div class="flex items-center justify-between gap-2">
						<legend class="float-left text-xs font-semibold text-brand-ink">{format(text.supplierNumber, { number: String(at + 1) })}</legend>
						{#if lines.length > 1}
							<IconButton icon="trash" tone="danger" size="sm" label={format(text.removeSupplier, { number: String(at + 1) })} onclick={() => lines.splice(at, 1)} />
						{/if}
					</div>
				{/if}
				<div class="grid gap-2 tablet:grid-cols-2">
					<TextField label={text.supplier} bind:value={line.supplier} suggestions={suppliers} maxlength={100} autocomplete="off" hint={text.supplierHint} required error={errors.get(`supplier${line.key}`)} />
					<TextField label={text.purchaseDate} type="date" max={todayIso()} bind:value={line.date} />
					<TextField label={unit ? format(text.stockInWithUnit, { unit }) : text.stockIn} inputmode="decimal" bind:value={line.qty} required error={errors.get(`qty${line.key}`)} />
					<TextField
						label={unit ? format(text.unitPriceWithUnit, { unit }) : text.unitPrice}
						inputmode="decimal"
						bind:value={line.price}
						hint={total === null ? (line.price.trim() === '' ? text.priceEmptyNote : undefined) : `${text.totalPrice}: ${formatRupiah(total)}`}
						error={errors.get(`price${line.key}`)}
					/>
				</div>
			</fieldset>
		{/each}
		{#if !current}
			<div><Button label={text.addSupplier} icon="plus" disabled={busy || lines.length >= MAX_LINES} onclick={addLine} /></div>
		{/if}
		{#if summary}
			<Banner tone="info" icon="calculator">{format(text.summary, summary)}</Banner>
		{/if}
		<TextArea label={termText.note} bind:value={note} rows={2} maxlength={255} error={errors.get('note')} />
	</FormSection>
	<FormSection icon="receipt" title={text.proofPhoto} description={text.proofDescription}>
		<PhotoField label={text.proofPhoto} variant="chooser" current={current?.proof_url ?? null} alt={format(text.proofOf, { name: current?.ingredient_name ?? '' })} bind:file={proof} disabled={busy} />
	</FormSection>
	{#if error && errors.count === 0}
		<div class="mt-4"><Banner tone="danger" icon="alert-triangle">{error}</Banner></div>
	{/if}

	{#snippet footer()}
		<SaveButton {busy} onclick={submit} />
		<CancelButton disabled={busy} onclick={onclose} />
	{/snippet}
</FormPage>
