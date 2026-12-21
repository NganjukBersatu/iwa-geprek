<script lang="ts">
	import { EMPTY_VALUE, formatNumber } from '$lib/format/currency';

	/** Selisih jumlah fisik terhadap stok akhir; kosong sampai jumlah fisik diisi. */
	// Bahan tidak langsung: kurangnya jumlah fisik adalah pemakaian, jadi tidak diwarnai merah.
	let { difference, unit, indirect = false }: { difference: number | null; unit: string; indirect?: boolean } = $props();
</script>

{#if difference === null}
	<span class="text-slate-300">{EMPTY_VALUE}</span>
{:else}
	<span class="font-semibold {difference < 0 ? (indirect ? 'text-slate-700' : 'text-danger-700') : difference > 0 ? 'text-info-700' : 'text-slate-700'}">{difference > 0 ? '+' : ''}{formatNumber(difference)} {unit}</span>
{/if}
