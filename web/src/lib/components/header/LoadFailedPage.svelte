<script lang="ts">
	import Button from '$lib/components/button/Button.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import { actionText } from '$lib/text/actions';
	import PageHeader from './PageHeader.svelte';
	import type { Back } from './types';

	/** A record page that could not be loaded: the reason, a retry, and still the way back to its list. */
	let { title, error, back, onretry }: { title: string; error: string; back: Back; onretry: () => void } = $props();
</script>

<div class="flex flex-col gap-4 tablet:gap-6">
	<PageHeader {title} {back} />
	<div class="mx-auto w-full max-w-lg py-6">
		<Card>
			<div class="flex flex-col items-start gap-3">
				<i class="ti ti-alert-triangle text-3xl text-slate-400" aria-hidden="true"></i>
				<p class="text-sm leading-6 text-slate-600">{error}</p>
				<Button label={actionText.retry} icon="refresh" onclick={onretry} />
			</div>
		</Card>
	</div>
</div>
