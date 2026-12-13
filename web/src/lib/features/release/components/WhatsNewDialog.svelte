<script lang="ts">
	import { onMount } from 'svelte';
	import Button from '$lib/components/button/Button.svelte';
	import Modal from '$lib/components/dialog/Modal.svelte';
	import ReleaseSections from './ReleaseSections.svelte';
	import { WEB_RELEASE } from '../release';
	import { WhatsNewState } from '../whats-new.svelte';
	import { releaseText } from '$lib/text/release';
	import { format } from '$lib/text/format';

	const whatsNew = new WhatsNewState();

	onMount(() => void whatsNew.load());
</script>

<Modal open={whatsNew.open} size="sm" title={releaseText.title} description={format(releaseText.version, { version: WEB_RELEASE.version })} onclose={() => whatsNew.close()}>
	<ReleaseSections />
	{#snippet footer()}
		<p class="text-xs text-slate-500 tablet:mr-auto">{releaseText.shownOnce}</p>
		<Button label={releaseText.understood} variant="primary" onclick={() => whatsNew.close()} />
	{/snippet}
</Modal>
