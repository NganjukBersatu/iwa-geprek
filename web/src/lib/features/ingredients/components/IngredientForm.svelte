<script lang="ts">
	import { controlText } from '$lib/text/controls';
	import Banner from '$lib/components/card/Banner.svelte';
	import CheckRow from '$lib/components/form/CheckRow.svelte';
	import type { Ingredient, IngredientBranchCreate, IngredientBranchUpdate, IngredientOptions } from '$lib/api/types';
	import { access } from '$lib/auth/access.svelte';
	import { formatNumber } from '$lib/format/currency';
	import CancelButton from '$lib/components/button/CancelButton.svelte';
	import SaveButton from '$lib/components/button/SaveButton.svelte';
	import Button from '$lib/components/button/Button.svelte';
	import FormPage from '$lib/components/form/FormPage.svelte';
	import FormSection from '$lib/components/form/FormSection.svelte';
	import BranchField from '$lib/components/form/BranchField.svelte';
	import MoneyField from '$lib/components/form/MoneyField.svelte';
	import PhotoField from '$lib/components/form/PhotoField.svelte';
	import QuantityUnitField from '$lib/components/form/QuantityUnitField.svelte';
	import SelectField from '$lib/components/form/SelectField.svelte';
	import TextField from '$lib/components/form/TextField.svelte';
	import { PAGES, ingredientPath } from '$lib/nav/pages';
	import { FieldErrors, focusRefused } from '$lib/components/form/field-errors.svelte';
	import { numberInput, parseNumber } from '$lib/format/number';
	import { untrack } from 'svelte';
	import { termText } from '$lib/text/terms';
	import { actionText } from '$lib/text/actions';
	import { ingredientText } from '$lib/text/ingredients';
	import { format } from '$lib/text/format';

	let {
		ingredient,
		options,
		canEverywhere = false,
		busy,
		error,
		fieldErrors = {},
		onsave,
		onremovephoto,
		indirectDefault = false,
		onclose
	}: {
		ingredient: Ingredient | null;
		options: IngredientOptions;
		canEverywhere?: boolean;
		busy: boolean;
		error: string;
		/** What the server refused, by field name, shown under the field itself. */
		fieldErrors?: Record<string, string>;
		onsave: (body: IngredientBranchCreate | IngredientBranchUpdate, photo: File | null, everywhere: boolean, outletId: string) => void;
		onremovephoto: () => void;
		/** Daftar Bahan Tidak Langsung membuka form baru dengan centang tidak langsung sudah menyala. */
		indirectDefault?: boolean;
		onclose: () => void;
	} = $props();

	const MAX_SHRINK = 100;
	// Sama dengan MIN_SPIKE_PERCENT dan MAX_SPIKE_PERCENT di backend.
	const MIN_SPIKE = 1;
	const MAX_SPIKE = 1000;
	const MAX_STOCK_NOTE = 255;
	const current = untrack(() => ingredient);
	// Bahan tidak langsung punya daftar sendiri, jadi jejaknya kembali ke Bahan Tidak Langsung.
	const listPage = (current?.is_indirect ?? untrack(() => indirectDefault)) ? PAGES.indirectIngredients : PAGES.ingredients;
	const trail = [
		{ label: listPage.label, href: listPage.path },
		...(current?.category ? [{ label: current.category }] : []),
		...(current ? [{ label: current.name, href: ingredientPath(current.id) }, { label: actionText.edit }] : [{ label: controlText.addIngredient }])
	];

	let name = $state(current?.name ?? '');
	let unit = $state(current?.unit_id ?? '');
	let category = $state(current?.category_id ?? '');
	let packagePrice = $state(current ? String(Math.round(Number(current.package_price))) : '');
	let packageSize = $state(current ? numberInput(current.package_size) : '1');
	let unitPrice = $state(current ? numberInput(current.unit_price) : '');
	let shrink = $state(current ? numberInput(current.shrink_tolerance) : '0');
	let minimum = $state(current ? numberInput(current.minimum) : '0');
	let spikeLimit = $state(current?.usage_spike_limit != null ? numberInput(current.usage_spike_limit) : '');
	let openingStock = $state('');
	let openingUnit = $state('');
	let counted = $state('');
	let countedUnit = $state('');
	let unitOldAmount = $state('');
	let unitNewAmount = $state('1');
	let stockNote = $state('');
	let recordFix = $state(false);
	let fixesLastChange = $state(false);
	let active = $state(current?.is_active ?? true);
	let available = $state(current?.is_available ?? true);
	let indirect = $state(current?.is_indirect ?? untrack(() => indirectDefault));
	let photo = $state<File | null>(null);
	let everywhere = $state(false);
	let outletId = $state('');
	const errors = new FieldErrors(
		{
			outlet_id: termText.branch,
			name: ingredientText.ingredientName,
			unit_id: termText.unit,
			unit_old_amount: ingredientText.unitRatio,
			unit_new_amount: ingredientText.unitRatio,
			category_id: termText.category,
			package_price: ingredientText.packagePrice,
			package_size: ingredientText.packageSize,
			unit_price: ingredientText.unitPrice,
			shrink_tolerance: ingredientText.shrinkTolerance,
			usage_spike_limit: ingredientText.spikeLimit,
			minimum: ingredientText.minimumLimit,
			opening_stock: ingredientText.openingStock,
			counted: ingredientText.recountCountedLabel,
			stock_note: ingredientText.recountReason
		},
		() => fieldErrors
	);

	// A refusal from the server puts the cursor in the first refused box.
	$effect(() => {
		if (Object.keys(fieldErrors).length > 0) void focusRefused();
	});

	const shared = $derived(current !== null && current.branch_count > 1);
	// Koreksi stok hanya untuk pemegang izin penyesuaian stok; server memeriksanya lagi.
	const canRecount = current !== null && access.allows('adjust_stock');
	const countedValue = $derived(counted.trim() ? parseNumber(counted) : null);
	// Pratinjau saja; angka yang tercatat dihitung server dari satuan isian.
	const countedInBase = $derived.by(() => {
		if (countedValue === null || !current) return null;
		const typed = options.units.find((item) => item.id === countedUnit);
		const own = options.units.find((item) => item.id === current.unit_id);
		if (!countedUnit || !typed?.base_factor || !own?.base_factor) return countedValue;
		return (countedValue * Number(typed.base_factor)) / Number(own.base_factor);
	});
	const oldUnit = $derived(options.units.find((item) => item.id === current?.unit_id));
	const newUnit = $derived(options.units.find((item) => item.id === unit));
	// Mengganti satuan bahan yang sudah ada mengonversi stok, harga, dan resepnya di server.
	const unitChanged = $derived(Boolean(current?.unit_id) && Boolean(unit) && unit !== current?.unit_id);
	const sameKind = $derived(Boolean(oldUnit?.dimension) && oldUnit?.dimension === newUnit?.dimension && Boolean(oldUnit?.base_factor) && Boolean(newUnit?.base_factor));
	const needsRatio = $derived(unitChanged && !sameKind);
	const difference = $derived(current && countedInBase !== null ? countedInBase - Number(current.balance) : null);
	const unitChoices = $derived(options.units.map((item) => ({ value: item.id, label: item.name })));
	const categoryChoices = $derived(options.categories.map((item) => ({ value: item.id, label: item.name })));

	function submit(): void {
		const found: Record<string, string> = {};
		const size = parseNumber(packageSize);
		const price = parseNumber(packagePrice || '0');
		const perUnit = unitPrice.trim() ? parseNumber(unitPrice) : null;
		const tolerance = parseNumber(shrink || '0');
		const least = parseNumber(minimum || '0');
		const opening = parseNumber(openingStock || '0');
		const spike = indirect && spikeLimit.trim() ? parseNumber(spikeLimit) : null;
		if (!current && !everywhere && !outletId) found.outlet_id = ingredientText.branchRequired;
		if (!name.trim()) found.name = ingredientText.nameRequired;
		if (!unit) found.unit_id = ingredientText.unitRequired;
		if (price === null || price < 0) found.package_price = ingredientText.packagePriceInvalid;
		if (size === null || size <= 0) found.package_size = ingredientText.packageSizeInvalid;
		if (unitPrice.trim() && (perUnit === null || perUnit < 0)) found.unit_price = ingredientText.unitPriceInvalid;
		if (tolerance === null || tolerance < 0 || tolerance > MAX_SHRINK) found.shrink_tolerance = format(ingredientText.shrinkInvalid, { max: MAX_SHRINK });
		if (indirect && spikeLimit.trim() && (spike === null || spike < MIN_SPIKE || spike > MAX_SPIKE)) found.usage_spike_limit = format(ingredientText.spikeLimitInvalid, { min: MIN_SPIKE, max: MAX_SPIKE });
		if (least === null || least < 0) found.minimum = ingredientText.minimumInvalid;
		if (!current && !everywhere && (opening === null || opening < 0)) found.opening_stock = ingredientText.openingStockInvalid;
		const oldAmount = needsRatio ? parseNumber(unitOldAmount) : null;
		const newAmount = needsRatio ? parseNumber(unitNewAmount) : null;
		if (needsRatio && (oldAmount === null || oldAmount <= 0)) found.unit_old_amount = ingredientText.unitRatioInvalid;
		if (needsRatio && (newAmount === null || newAmount <= 0)) found.unit_new_amount = ingredientText.unitRatioInvalid;
		const recounting = canRecount && !unitChanged && counted.trim() !== '';
		if (recounting && (countedValue === null || countedValue < 0)) found.counted = ingredientText.recountCountedInvalid;
		if (recounting && !stockNote.trim()) found.stock_note = ingredientText.recountReasonRequired;
		if (!errors.check(found)) return;
		if (size === null || price === null || tolerance === null || least === null) return;
		const body = {
			name: name.trim(),
			unit_id: unit,
			category_id: category || null,
			package_price: String(price),
			package_size: String(size),
			shrink_tolerance: String(tolerance),
			minimum: String(least),
			is_indirect: indirect,
			usage_spike_limit: spike === null ? null : String(spike)
		};
		// Stok tiap cabang berbeda, jadi bahan untuk semua cabang tidak membawa stok awal.
		if (!current) return onsave({ ...body, unit_price: perUnit === null ? null : String(perUnit), ...(everywhere ? {} : { opening_stock: String(opening ?? 0), opening_stock_unit_id: openingUnit || null }) }, photo, everywhere, outletId);
		const stock = recounting && countedValue !== null ? { counted: String(countedValue), counted_unit_id: countedUnit || null, stock_note: stockNote.trim(), record_fix: recordFix, fixes_last_change: fixesLastChange } : {};
		if (unitChanged) {
			// Isi kemasan, harga satuan, dan batas minimum dikonversi server, jadi angka lama di formulir tidak ikut dikirim.
			const { package_size: _size, minimum: _minimum, ...kept } = body;
			const ratio = needsRatio ? { unit_old_amount: String(oldAmount), unit_new_amount: String(newAmount) } : {};
			return onsave({ ...kept, is_active: active, is_available: available, ...ratio }, photo, false, current.outlet_id);
		}
		onsave({ ...body, unit_price: perUnit === null ? undefined : String(perUnit), is_active: active, is_available: available, ...stock }, photo, false, current.outlet_id);
	}
</script>

<FormPage title={current ? format(controlText.editName, { name: current.name }) : controlText.addIngredient} description={ingredientText.formDescription} stacked {trail} {busy} {onclose}>
	<FormSection icon="package" title={termText.ingredient} description={ingredientText.nameSectionDescription}>
		{#if !current && !everywhere}
			<BranchField bind:value={outletId} error={errors.get('outlet_id')} />
		{/if}
		<div class="grid gap-2 tablet:grid-cols-2">
			<TextField label={ingredientText.ingredientName} bind:value={name} maxlength={255} required error={errors.get('name')} />
			<SelectField label={termText.unit} bind:value={unit} options={unitChoices} empty={ingredientText.chooseUnit} required error={errors.get('unit_id')} />
		</div>
		{#if unitChanged}
			<div class="flex flex-col gap-2 rounded-lg bg-warning-50 px-3 py-2">
				<p class="text-xs text-warning-700">{format(ingredientText.unitChangeNote, { source: oldUnit?.name ?? '', target: newUnit?.name ?? '' })}</p>
				{#if needsRatio}
					<div class="grid gap-2 tablet:grid-cols-2">
						<TextField label={format(ingredientText.unitOldAmount, { unit: oldUnit?.name ?? '' })} inputmode="decimal" bind:value={unitOldAmount} required error={errors.get('unit_old_amount')} />
						<TextField label={format(ingredientText.unitNewAmount, { unit: newUnit?.name ?? '' })} inputmode="decimal" bind:value={unitNewAmount} required error={errors.get('unit_new_amount')} />
					</div>
				{/if}
			</div>
		{/if}
		{#if shared}
			<p class="rounded-lg bg-brand-page px-3 py-2 text-xs text-slate-600">{format(ingredientText.ingredientUsedInBranches, { count: current?.branch_count ?? '' })}</p>
		{/if}
		<div class="grid gap-2 tablet:grid-cols-2 tablet:items-end">
			<SelectField label={termText.category} bind:value={category} options={categoryChoices} empty={termText.noCategory} error={errors.get('category_id')} />
			{#if current}
				<div class="flex flex-wrap items-center gap-x-6 gap-y-2 tablet:h-10">
					<CheckRow label={termText.active} checked={active} onchange={() => (active = !active)} />
					<CheckRow label={ingredientText.available} checked={available} onchange={() => (available = !available)} />
				</div>
			{:else if canEverywhere}
				<CheckRow label={ingredientText.addToAllBranches} hint={ingredientText.addToAllBranchesHint} checked={everywhere} onchange={() => (everywhere = !everywhere)} />
			{/if}
		</div>
	</FormSection>
	<FormSection icon="cash" title={termText.price} description={ingredientText.priceSectionDescription}>
		<div class="grid gap-2 tablet:grid-cols-3">
			<MoneyField label={ingredientText.packagePriceRupiah} bind:value={packagePrice} error={errors.get('package_price')} />
			<TextField label={ingredientText.packageSize} inputmode="decimal" bind:value={packageSize} hint={ingredientText.packageSizeHint} disabled={unitChanged} error={errors.get('package_size')} />
			<TextField label={ingredientText.unitPriceRupiah} inputmode="decimal" bind:value={unitPrice} hint={ingredientText.unitPriceHint} disabled={unitChanged} error={errors.get('unit_price')} />
		</div>
	</FormSection>
	<FormSection icon="box" title={termText.stock} description={ingredientText.stockSectionDescription}>
		{#if !current && everywhere}
			<p class="rounded-lg bg-brand-page px-3 py-2 text-xs text-slate-600">{ingredientText.openingStockEverywhere}</p>
		{:else if !current}
			<QuantityUnitField label={ingredientText.openingStock} bind:value={openingStock} bind:unitId={openingUnit} baseUnitId={unit} units={options.units} hint={ingredientText.openingStockHint} error={errors.get('opening_stock')} />
		{:else if canRecount && !unitChanged}
			<p class="text-sm text-slate-600">{ingredientText.recountCurrent}: <strong class="text-slate-800">{formatNumber(current.balance)} {current.unit}</strong></p>
			<div class="grid gap-2 tablet:grid-cols-2">
				<div class="flex flex-col gap-1">
					<QuantityUnitField label={ingredientText.recountCountedLabel} bind:value={counted} bind:unitId={countedUnit} baseUnitId={current.unit_id ?? ''} units={options.units} hint={ingredientText.recountCountedHint} error={errors.get('counted')} />
					{#if difference !== null && !errors.get('counted')}
						<p class="text-xs font-semibold {difference < 0 ? 'text-danger-700' : difference > 0 ? 'text-success-700' : 'text-slate-500'}">
							{difference === 0 ? ingredientText.recountUnchanged : format(ingredientText.recountDifference, { difference: `${difference > 0 ? '+' : ''}${formatNumber(difference)}`, unit: current.unit })}
						</p>
					{/if}
				</div>
				<TextField label={ingredientText.recountReason} bind:value={stockNote} maxlength={MAX_STOCK_NOTE} hint={ingredientText.recountReasonHint} required={counted.trim() !== ''} error={errors.get('stock_note')} />
			</div>
			{#if counted.trim() !== ''}
				<CheckRow label={ingredientText.fixesLastChange} hint={ingredientText.fixesLastChangeHint} checked={fixesLastChange} onchange={() => { fixesLastChange = !fixesLastChange; recordFix = false; }} />
				<CheckRow label={ingredientText.recordFix} hint={ingredientText.recordFixHint} checked={recordFix} onchange={() => { recordFix = !recordFix; fixesLastChange = false; }} />
				{#if errors.get('fixes_last_change')}
					<p class="text-xs text-danger-700" role="alert">{errors.get('fixes_last_change')}</p>
				{/if}
			{/if}
		{/if}
		<div class="grid gap-2 tablet:grid-cols-2">
			{#if indirect}
				<TextField label={ingredientText.spikeLimitPercent} inputmode="decimal" bind:value={spikeLimit} hint={ingredientText.spikeLimitHint} error={errors.get('usage_spike_limit')} />
			{:else}
				<TextField label={ingredientText.shrinkTolerancePercent} inputmode="decimal" bind:value={shrink} hint={ingredientText.shrinkToleranceHint} error={errors.get('shrink_tolerance')} />
			{/if}
			<TextField label={ingredientText.minimumLimit} inputmode="decimal" bind:value={minimum} hint={ingredientText.minimumLimitHint} disabled={unitChanged} error={errors.get('minimum')} />
		</div>
		<CheckRow label={ingredientText.indirect} hint={ingredientText.indirectHint} checked={indirect} onchange={() => (indirect = !indirect)} />
	</FormSection>
	<FormSection icon="photo" title={termText.photo} description={ingredientText.photoHint}>
		<PhotoField label={ingredientText.photo} variant="chooser" current={current?.photo_url ?? null} alt={current?.name ?? ''} bind:file={photo} disabled={busy}>
			{#snippet actions()}
				{#if current?.photo_url && !photo}
					<Button label={ingredientText.discardPhoto} icon="trash" variant="dangerSoft" small disabled={busy} onclick={onremovephoto} />
				{/if}
			{/snippet}
		</PhotoField>
	</FormSection>
	{#if error && errors.count === 0}
		<div class="mt-4"><Banner tone="danger" icon="alert-triangle">{error}</Banner></div>
	{/if}

	{#snippet footer()}
		<SaveButton busy={busy} onclick={submit} />
		<CancelButton disabled={busy} onclick={onclose} />
	{/snippet}
</FormPage>
