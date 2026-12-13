<script lang="ts">
	import { api } from '$lib/api';
	import { userMessage } from '$lib/api/user-message';
	import type { IngredientDailyUse, IngredientDailyUseState, Ingredient } from '$lib/api/types';
	import CancelButton from '$lib/components/button/CancelButton.svelte';
	import SaveButton from '$lib/components/button/SaveButton.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import BranchField from '$lib/components/form/BranchField.svelte';
	import FormPage from '$lib/components/form/FormPage.svelte';
	import FormSection from '$lib/components/form/FormSection.svelte';
	import PhotoField from '$lib/components/form/PhotoField.svelte';
	import TextArea from '$lib/components/form/TextArea.svelte';
	import TextField from '$lib/components/form/TextField.svelte';
	import { FieldErrors, focusRefused } from '$lib/components/form/field-errors.svelte';
	import { formatNumber } from '$lib/format/currency';
	import { numberInput, parseNumber } from '$lib/format/number';
	import { PAGES } from '$lib/nav/pages';
	import { controlText } from '$lib/text/controls';
	import { format } from '$lib/text/format';
	import { ingredientLossText as text } from '$lib/text/ingredient-losses';
	import { termText } from '$lib/text/terms';
	import IngredientPicker from '../../ingredients/components/IngredientPicker.svelte';

	let {
		busy,
		error,
		fieldErrors = {},
		onsave,
		onclose
	}: {
		busy: boolean;
		error: string;
		/** What the server refused, by field name, shown under the field itself. */
		fieldErrors?: Record<string, string>;
		onsave: (body: IngredientDailyUse, proof: File | null, outletId: string) => void;
		onclose: () => void;
	} = $props();

	let outletId = $state('');
	let ingredient = $state('');
	let picked = $state<Ingredient | null>(null);
	let day = $state<IngredientDailyUseState | null>(null);
	let loadError = $state('');
	let previous = $state('');
	let opened = $state('');
	let remaining = $state('');
	let note = $state('');
	let proof = $state<File | null>(null);

	const unit = $derived(picked?.unit ?? '');
	const trail = [{ label: PAGES.indirectUsage.label, href: PAGES.indirectUsage.path }, { label: text.recordUse }];
	const errors = new FieldErrors(
		{ outlet_id: termText.branch, ingredient_id: termText.ingredient, previous: text.leftBefore, opened: text.openedToday, remaining: text.leftToday, note: termText.note },
		() => fieldErrors
	);
	const withUnit = (label: string) => (unit ? format(controlText.quantityWithUnitBrackets, { unit }).replace(termText.quantity, label) : label);
	const firstEntry = $derived(day !== null && day.previous === null);
	const used = $derived.by(() => {
		const carried = day?.previous != null ? Number(day.previous) : previous.trim() === '' ? 0 : parseNumber(previous);
		const taken = parseNumber(opened);
		const left = parseNumber(remaining);
		return carried === null || taken === null || left === null ? null : Math.round((carried + taken - left) * 1000) / 1000;
	});

	// A refusal from the server puts the cursor in the first refused box.
	$effect(() => {
		if (Object.keys(fieldErrors).length > 0) void focusRefused();
	});

	// Jawaban yang datang setelah bahan diganti diabaikan.
	$effect(() => {
		const wanted = ingredient;
		const branch = outletId;
		day = null;
		loadError = '';
		previous = opened = remaining = note = '';
		if (!wanted || !branch) return;
		api.ingredientMovements.dailyUseState(branch, wanted).then(
			(found) => {
				if (wanted !== ingredient) return;
				day = found;
				opened = found.opened == null ? '' : numberInput(found.opened);
				remaining = found.remaining == null ? '' : numberInput(found.remaining);
				note = found.note ?? '';
			},
			(failure) => (loadError = userMessage(failure, text.stateFailed))
		);
	});

	const notCount = (value: string) => {
		const amount = parseNumber(value);
		return amount === null || amount < 0;
	};

	function submit(): void {
		const found: Record<string, string> = {};
		if (!outletId) found.outlet_id = text.branchRequired;
		if (outletId && !ingredient) found.ingredient_id = text.ingredientRequired;
		if (ingredient && firstEntry && previous.trim() !== '' && notCount(previous)) found.previous = text.countInvalid;
		if (ingredient && notCount(opened)) found.opened = text.countInvalid;
		if (ingredient && notCount(remaining)) found.remaining = text.countInvalid;
		else if (used !== null && used < 0) found.remaining = text.leftTooBig;
		if (!errors.check(found) || !day) return;
		onsave(
			{
				ingredient_id: ingredient,
				opened: String(parseNumber(opened)),
				remaining: String(parseNumber(remaining)),
				previous: firstEntry && previous.trim() !== '' ? String(parseNumber(previous)) : null,
				note: note.trim() || null
			},
			proof,
			outletId
		);
	}
</script>

<FormPage title={text.recordUse} description={text.useFormDescription} stacked {trail} {busy} {onclose}>
	<FormSection icon="flame" title={text.usedIngredients} description={text.dailyNote}>
		<div class="grid gap-2 tablet:grid-cols-2">
			<BranchField bind:value={outletId} error={errors.get('outlet_id')} />
			{#if outletId}
				<div class="flex flex-col gap-1" tabindex="-1" aria-invalid={errors.get('ingredient_id') ? true : undefined}>
					<IngredientPicker bind:value={ingredient} bind:picked {outletId} indirect />
					{#if errors.get('ingredient_id')}<p class="text-xs text-danger-700" role="alert">{errors.get('ingredient_id')}</p>{/if}
				</div>
			{/if}
		</div>
		{#if day}
			{#if day.opened != null}
				<Banner tone="info" icon="info-circle">{text.alreadyToday}</Banner>
			{/if}
			<div class="grid gap-2 tablet:grid-cols-3">
				{#if firstEntry}
					<TextField label={withUnit(text.leftBefore)} inputmode="decimal" bind:value={previous} hint={text.leftBeforeFirstHint} error={errors.get('previous')} />
				{:else}
					<TextField label={withUnit(text.leftBefore)} value={numberInput(day.previous ?? 0)} disabled hint={text.leftBeforeHint} />
				{/if}
				<TextField label={withUnit(text.openedToday)} inputmode="decimal" bind:value={opened} required error={errors.get('opened')} />
				<TextField label={withUnit(text.leftToday)} inputmode="decimal" bind:value={remaining} required error={errors.get('remaining')} />
			</div>
			{#if used !== null && used >= 0}
				<Banner tone="info" icon="calculator">{format(text.usedSummary, { qty: `${formatNumber(used)} ${unit}` })}</Banner>
			{/if}
		{/if}
		<TextArea label={termText.note} bind:value={note} rows={2} maxlength={255} error={errors.get('note')} />
	</FormSection>
	<FormSection icon="photo" title={text.proofPhoto} description={text.proofHint}>
		<PhotoField label={text.proofPhoto} variant="chooser" current={null} alt={text.proofPhoto} bind:file={proof} disabled={busy} />
	</FormSection>
	{#if error && errors.count === 0}
		<div class="mt-4"><Banner tone="danger" icon="alert-triangle">{error}</Banner></div>
	{/if}
	{#if loadError}
		<div class="mt-4"><Banner tone="danger" icon="alert-triangle">{loadError}</Banner></div>
	{/if}

	{#snippet footer()}
		<SaveButton {busy} onclick={submit} />
		<CancelButton disabled={busy} onclick={onclose} />
	{/snippet}
</FormPage>
