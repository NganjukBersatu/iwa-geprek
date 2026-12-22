<script lang="ts">
	import ButtonRow from '$lib/components/button/ButtonRow.svelte';
	import type { Snippet } from 'svelte';

	/** The bar with the save button of every form; it stays at the bottom edge while the form scrolls. */
	let { class: className = '', children }: { class?: string; children: Snippet } = $props();
</script>

<!-- Di HP bilah turun sejauh jarak tepi halaman, supaya isian tidak terlihat di bawahnya. -->
<div data-form-actions class="sticky -bottom-3 z-10 -mx-3 border-t border-slate-100 bg-white px-4 py-3 hp-besar:-bottom-4 hp-besar:-mx-4 tablet:bottom-0 tablet:mx-0 tablet:rounded-xl tablet:border {className}"><ButtonRow>{@render children()}</ButtonRow></div>
