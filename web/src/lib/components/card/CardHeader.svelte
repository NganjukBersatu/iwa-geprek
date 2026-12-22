<script lang="ts">
	import type { Snippet } from 'svelte';
	import ButtonRow from '$lib/components/button/ButtonRow.svelte';
	import IconTile from './IconTile.svelte';
	import type { Tone } from './tone';

	let {
		title,
		description,
		icon,
		tone = 'brand',
		actions,
		stacked = false,
		divided = false,
		class: className = ''
	}: {
		title: string;
		description?: string;
		icon?: string;
		tone?: Tone;
		actions?: Snippet;
		/** The button goes under the text on a phone, for a label too long to stand beside the title. */
		stacked?: boolean;
		divided?: boolean;
		class?: string;
	} = $props();
</script>

<!-- Di HP satu tombol berada di samping judul, dan dua tombol atau lebih menjadi satu baris penuh di bawahnya. -->
<header class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1 tablet:items-start {divided ? 'border-b border-slate-100 p-4 tablet:p-5' : ''} {className}">
	<h2 class="font-semibold text-slate-800">{title}</h2>
	{#if description}
		<p class="text-xs text-slate-500 max-tablet:col-span-2 tablet:row-start-2">{description}</p>
	{/if}
	<div class="col-start-2 row-start-1 flex items-center gap-2 tablet:row-span-2 {stacked ? 'max-tablet:col-span-2 max-tablet:col-start-1 max-tablet:row-start-3 max-tablet:mt-2' : ''} max-tablet:has-[.btn+.btn]:col-span-2 max-tablet:has-[.btn+.btn]:col-start-1 max-tablet:has-[.btn+.btn]:row-start-3 max-tablet:has-[.btn+.btn]:mt-2">
		{#if actions}
			<ButtonRow class="tablet:justify-end max-tablet:[&>.btn]:px-2! max-tablet:[&>.btn]:text-xs!">{@render actions()}</ButtonRow>
		{/if}
		{#if icon}
			<span class={actions ? 'max-tablet:hidden' : ''}><IconTile {icon} {tone} size="sm" /></span>
		{/if}
	</div>
</header>
