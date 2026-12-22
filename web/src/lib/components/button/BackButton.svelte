<script lang="ts">
	import Button from './Button.svelte';

	/** The only back arrow in the app, with the destination as its accessible name; the same plain arrow at the page edge on every screen, with a 44 px area for touch. */
	let { label, href, onclick, disabled = false }: { label: string; href?: string; onclick?: () => void; disabled?: boolean } = $props();
</script>

<Button
	{label}
	{href}
	{onclick}
	{disabled}
	icon="arrow-left"
	variant="tertiary"
	small
	compact
	iconOnly
	class="-ml-3 size-11 border-transparent! bg-transparent! text-brand-ink! hover:bg-brand-tint! pointer-fine:-ml-1 pointer-fine:mr-2 pointer-fine:size-7 [&>i]:text-xl!"
/>
