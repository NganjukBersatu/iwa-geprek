<script lang="ts">
	import type { Snippet } from 'svelte';
	import { tones, type Tone } from './tone';

	let {
		tone = 'info',
		icon = 'info-circle',
		title,
		children,
		action
	}: {
		tone?: Tone;
		icon?: string;
		title?: string;
		children?: Snippet;
		action?: Snippet;
	} = $props();
</script>

<!-- Di HP tombolnya selalu di bawah teks dan sejajar dengan awal teksnya. -->
<div class="flex flex-wrap items-start gap-2.5 tablet:flex-nowrap rounded-lg border p-3 {tones[tone].banner}" role={tone === 'danger' ? 'alert' : 'status'}>
	<i class="ti ti-{icon} text-base" aria-hidden="true"></i>
	<div class="min-w-0 grow basis-40 text-xs tablet:flex-1">
		{#if title}
			<p class="font-semibold">{title}</p>
		{/if}
		{#if children}
			<div class="leading-4 {title ? 'mt-0.5' : ''}">{@render children()}</div>
		{/if}
	</div>
	{#if action}
		<div class="shrink-0 max-tablet:w-full max-tablet:pl-6.5">{@render action()}</div>
	{/if}
</div>
