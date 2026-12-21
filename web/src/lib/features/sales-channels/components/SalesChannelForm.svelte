<script lang="ts">
	import { untrack } from 'svelte';
	import type { SalesChannel, SalesChannelCreate, SalesChannelUpdate } from '$lib/api/types';
	import CancelButton from '$lib/components/button/CancelButton.svelte';
	import DeleteButton from '$lib/components/button/DeleteButton.svelte';
	import SaveButton from '$lib/components/button/SaveButton.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import BranchField from '$lib/components/form/BranchField.svelte';
	import CheckRow from '$lib/components/form/CheckRow.svelte';
	import { FieldErrors, focusRefused } from '$lib/components/form/field-errors.svelte';
	import FormPage from '$lib/components/form/FormPage.svelte';
	import FormSection from '$lib/components/form/FormSection.svelte';
	import MoneyField from '$lib/components/form/MoneyField.svelte';
	import PhotoField from '$lib/components/form/PhotoField.svelte';
	import SelectField from '$lib/components/form/SelectField.svelte';
	import TextField from '$lib/components/form/TextField.svelte';
	import { formatRupiah, rupiahInput, rupiahValue } from '$lib/format/currency';
	import { PAGES, salesChannelPath } from '$lib/nav/pages';
	import { actionText } from '$lib/text/actions';
	import { controlText } from '$lib/text/controls';
	import { format } from '$lib/text/format';
	import { salesChannelText } from '$lib/text/sales-channels';
	import { termText } from '$lib/text/terms';
	import { isStore } from '../columns';
	import { MARKUP_AMOUNT, MARKUP_PERCENT, ROUNDING_STEPS } from '../pricing';

	let {
		channel,
		busy,
		error,
		fieldErrors = {},
		onsave,
		onupload,
		onremovelogo,
		onclose
	}: {
		channel: SalesChannel | null;
		busy: boolean;
		error: string;
		/** What the server refused, by field name, shown under the field itself. */
		fieldErrors?: Record<string, string>;
		onsave: (body: SalesChannelCreate | SalesChannelUpdate, outletId: string) => void;
		onupload: (file: File) => void;
		onremovelogo: () => void;
		onclose: () => void;
	} = $props();

	const MAX_LABEL_LENGTH = 40;
	const MAX_PERCENT = 100;
	const MAX_AMOUNT = 1_000_000;
	const current = untrack(() => channel);
	const store = current !== null && isStore(current);
	const trail = [
		{ label: PAGES.salesChannels.label, href: PAGES.salesChannels.path },
		...(current ? [{ label: current.label, href: salesChannelPath(current.id) }, { label: actionText.edit }] : [{ label: salesChannelText.addSource }])
	];
	const markupKinds = [
		{ value: MARKUP_AMOUNT, label: salesChannelText.markupAmountOption },
		{ value: MARKUP_PERCENT, label: salesChannelText.markupPercentOption }
	];
	const roundingSteps = ROUNDING_STEPS.map((step) => ({ value: String(step), label: step === 0 ? salesChannelText.roundingNone : format(salesChannelText.roundingStep, { amount: formatRupiah(step) }) }));

	let outletId = $state(current?.outlet_id ?? '');
	let label = $state(current?.label ?? '');
	let markupKind = $state(current?.price_markup_kind ?? MARKUP_AMOUNT);
	let markupPercent = $state(String(current?.price_markup_percent ?? 0));
	let markupAmount = $state(rupiahInput(current?.price_markup_amount ?? 0));
	let rounding = $state(String(Number(current?.price_rounding ?? 0)));
	let includesTax = $state(current?.includes_restaurant_tax ?? false);
	let commission = $state(String(current?.commission_percent ?? 0));
	let commissionTax = $state(String(current?.commission_tax_percent ?? 0));
	let fixedFee = $state(rupiahInput(current?.fixed_fee ?? 0));
	let needsRef = $state(current?.needs_external_ref ?? false);
	let position = $state(String(current?.position ?? 0));
	let allBranches = $state(false);
	const errors = new FieldErrors(
		{
			outlet_id: termText.branch,
			label: salesChannelText.displayName,
			price_markup_percent: salesChannelText.markupPercent,
			price_markup_amount: salesChannelText.markupAmount,
			commission_percent: salesChannelText.commissionPercent,
			commission_tax_percent: salesChannelText.commissionTaxPercent,
			fixed_fee: salesChannelText.fixedFee,
			position: salesChannelText.sortOrder
		},
		() => fieldErrors
	);

	// A refusal from the server puts the cursor in the first refused box.
	$effect(() => {
		if (Object.keys(fieldErrors).length > 0) void focusRefused();
	});

	const percentOf = (text: string): number => Number(text.replace(',', '.'));
	const validPercent = (value: number): boolean => Number.isFinite(value) && value >= 0 && value <= MAX_PERCENT;

	function submit(): void {
		const found: Record<string, string> = {};
		if (!current && !outletId) found.outlet_id = salesChannelText.branchRequired;
		if (!label.trim()) found.label = salesChannelText.displayNameRequired;
		const percents = { price_markup_percent: percentOf(markupPercent), commission_percent: percentOf(commission), commission_tax_percent: percentOf(commissionTax) };
		for (const [field, value] of Object.entries(percents)) {
			if (!validPercent(value)) found[field] = salesChannelText.percentInvalid;
		}
		const amounts = { price_markup_amount: rupiahValue(markupAmount), fixed_fee: rupiahValue(fixedFee) };
		for (const [field, value] of Object.entries(amounts)) {
			if (value > MAX_AMOUNT) found[field] = salesChannelText.amountInvalid;
		}
		if (!errors.check(found)) return;
		const order = Math.max(0, Math.trunc(Number(position) || 0));
		if (store) return onsave({ position: order, all_branches: false }, outletId);
		const shared = {
			label: label.trim(),
			price_markup_kind: markupKind as SalesChannelCreate['price_markup_kind'],
			price_markup_percent: String(percents.price_markup_percent),
			price_markup_amount: String(amounts.price_markup_amount),
			price_rounding: rounding,
			includes_restaurant_tax: includesTax,
			commission_percent: String(percents.commission_percent),
			commission_tax_percent: String(percents.commission_tax_percent),
			fixed_fee: String(amounts.fixed_fee),
			needs_external_ref: needsRef,
			all_branches: allBranches
		};
		onsave(current ? { ...shared, position: order } : shared, outletId);
	}
</script>

<FormPage title={channel ? format(controlText.editName, { name: channel.label }) : salesChannelText.addSource} description={channel ? salesChannelText.formDescription : salesChannelText.logoAfterSave} stacked {trail} {busy} {onclose}>
	{#if store}
		<Banner tone="info" icon="info-circle">{salesChannelText.storeLocked}</Banner>
	{/if}
	<FormSection icon="building-store" title={salesChannelText.sourceSection} description={salesChannelText.sourceSectionDescription}>
		{#if !channel}
			<BranchField bind:value={outletId} error={errors.get('outlet_id')} />
		{/if}
		<div class="grid gap-2 tablet:grid-cols-2">
			<TextField label={salesChannelText.displayName} bind:value={label} maxlength={MAX_LABEL_LENGTH} required disabled={store} error={errors.get('label')} />
			{#if channel}
				<TextField label={salesChannelText.sortOrder} type="number" inputmode="numeric" bind:value={position} error={errors.get('position')} />
			{/if}
		</div>
		{#if !store}
			<CheckRow label={salesChannelText.needsExternalRef} hint={salesChannelText.needsExternalRefHint} checked={needsRef} onchange={() => (needsRef = !needsRef)} />
		{/if}
	</FormSection>
	{#if !store}
		<FormSection icon="tag" title={salesChannelText.priceSection} description={salesChannelText.priceSectionDescription}>
			<div class="grid gap-2 tablet:grid-cols-2">
				<SelectField label={salesChannelText.markupKind} bind:value={markupKind} options={markupKinds} />
				{#if markupKind === MARKUP_AMOUNT}
					<MoneyField label={salesChannelText.markupAmount} bind:value={markupAmount} hint={salesChannelText.markupAmountHint} error={errors.get('price_markup_amount')} />
				{:else}
					<TextField label={salesChannelText.markupPercent} type="text" inputmode="decimal" bind:value={markupPercent} hint={salesChannelText.markupPercentHint} error={errors.get('price_markup_percent')} />
				{/if}
				<SelectField label={salesChannelText.rounding} bind:value={rounding} options={roundingSteps} />
			</div>
			<CheckRow label={salesChannelText.includesRestaurantTax} hint={salesChannelText.includesRestaurantTaxHint} checked={includesTax} onchange={() => (includesTax = !includesTax)} />
		</FormSection>
		<FormSection icon="percentage" title={salesChannelText.feeSection} description={salesChannelText.feeSectionDescription}>
			<div class="grid gap-2 tablet:grid-cols-2">
				<TextField label={salesChannelText.commissionPercent} type="text" inputmode="decimal" bind:value={commission} hint={salesChannelText.commissionHint} error={errors.get('commission_percent')} />
				<TextField label={salesChannelText.commissionTaxPercent} type="text" inputmode="decimal" bind:value={commissionTax} hint={salesChannelText.commissionTaxHint} error={errors.get('commission_tax_percent')} />
				<MoneyField label={salesChannelText.fixedFee} bind:value={fixedFee} hint={salesChannelText.fixedFeeHint} error={errors.get('fixed_fee')} />
			</div>
		</FormSection>
		{#if channel}
			<FormSection icon="photo" title={salesChannelText.logo} description={salesChannelText.logoSectionDescription}>
				<PhotoField label={salesChannelText.logoLabel} current={channel.logo_url} alt={format(salesChannelText.logoOf, { name: channel.label })} disabled={busy} onpick={onupload}>
					{#snippet actions()}
						{#if channel.logo_url}
							<DeleteButton label={salesChannelText.removeLogo} small disabled={busy} onclick={onremovelogo} />
						{/if}
					{/snippet}
				</PhotoField>
			</FormSection>
		{/if}
		<FormSection icon="building-store" title={salesChannelText.branchSection} description={salesChannelText.branchSectionDescription}>
			<CheckRow label={salesChannelText.allBranches} hint={salesChannelText.allBranchesHint} checked={allBranches} onchange={() => (allBranches = !allBranches)} />
		</FormSection>
	{/if}
	{#if error && errors.count === 0}
		<div class="mt-4"><Banner tone="danger" icon="alert-triangle">{error}</Banner></div>
	{/if}

	{#snippet footer()}
		<SaveButton {busy} onclick={submit} />
		<CancelButton disabled={busy} onclick={onclose} />
	{/snippet}
</FormPage>
