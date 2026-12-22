<script lang="ts">
	import type { Snippet } from 'svelte';
	import SaveButton from '$lib/components/button/SaveButton.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import FormActions from './FormActions.svelte';
	import { unsavedChanges } from './unsaved-changes.svelte';

	/** Settings edited in place, without a page of their own: the cards, the refusal, and the same save bar as FormPage; leaving with unsaved changes asks first. */
	let { busy, error = '', onsave, children }: { busy: boolean; error?: string; onsave: () => void; children: Snippet } = $props();

	$effect(() => {
		if (busy) unsavedChanges.clear();
	});

	// Simpanan yang ditolak masih berisi perubahan.
	$effect(() => {
		if (error) unsavedChanges.touch();
	});
</script>

<div class="flex flex-col gap-4 tablet:gap-6" use:unsavedChanges.watch>
	{@render children()}
	{#if error}<Banner tone="danger" icon="alert-triangle">{error}</Banner>{/if}
	<FormActions><SaveButton {busy} onclick={onsave} /></FormActions>
</div>
