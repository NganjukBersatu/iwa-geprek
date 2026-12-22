<script lang="ts">
	import { formatNumber } from '$lib/format/currency';
	import { parseNumber } from '$lib/format/number';
	import { format } from '$lib/text/format';
	import { formText } from '$lib/text/form';
	import SelectField from './SelectField.svelte';
	import TextField from './TextField.svelte';
	import type { UnitChoice } from './types';

	/** Jumlah yang boleh diketik dalam satuan lain sekelompok (kg untuk bahan bergram); server yang mengonversi, layar hanya menampilkan pratinjaunya. */
	let {
		label,
		value = $bindable(''),
		unitId = $bindable(''),
		baseUnitId,
		units,
		hint,
		error,
		required = false
	}: {
		label: string;
		value?: string;
		/** Satuan isian; kosong berarti satuan bahan itu sendiri. */
		unitId?: string;
		baseUnitId: string;
		units: UnitChoice[];
		hint?: string;
		error?: string;
		required?: boolean;
	} = $props();

	const base = $derived(units.find((unit) => unit.id === baseUnitId));
	const choices = $derived(base?.dimension ? units.filter((unit) => unit.dimension === base.dimension && unit.base_factor) : base ? [base] : []);
	const chosen = $derived(choices.find((unit) => unit.id === unitId) ?? base);
	const preview = $derived.by(() => {
		if (!base || !chosen || chosen.id === base.id || !chosen.base_factor || !base.base_factor) return '';
		const amount = parseNumber(value);
		if (amount === null) return '';
		return format(formText.convertedPreview, { amount: formatNumber((amount * Number(chosen.base_factor)) / Number(base.base_factor)), unit: base.name });
	});

	// Satuan bahan berganti (misalnya di form Tambah bahan) maka isian kembali ke satuan bahan itu.
	$effect(() => {
		if (unitId && !choices.some((unit) => unit.id === unitId)) unitId = '';
	});
</script>

<div class="grid items-start gap-2 {base ? 'grid-cols-[minmax(0,1fr)_8rem]' : ''}">
	<TextField {label} inputmode="decimal" bind:value hint={preview || hint} {error} {required} />
	{#if choices.length > 1}
		<SelectField label={formText.quantityUnit} value={chosen?.id ?? ''} options={choices.map((unit) => ({ value: unit.id, label: unit.name }))} onchange={(next) => (unitId = next === baseUnitId ? '' : next)} />
	{:else if base}
		<div class="flex flex-col gap-1">
			<span class="text-xs font-semibold text-slate-600">{formText.quantityUnit}</span>
			<span class="flex h-10 items-center text-sm text-slate-600">{base.name}</span>
		</div>
	{/if}
</div>
