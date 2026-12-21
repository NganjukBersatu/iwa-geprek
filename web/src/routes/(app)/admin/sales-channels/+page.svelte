<script lang="ts">
	import { goto } from '$app/navigation';
	import Button from '$lib/components/button/Button.svelte';
	import ManageShell from '$lib/features/manage/ManageShell.svelte';
	import SalesChannelsView from '$lib/features/sales-channels/components/SalesChannelsView.svelte';
	import { SalesChannelsState } from '$lib/features/sales-channels/sales-channels.svelte';
	import { PAGES, salesChannelNewPath } from '$lib/nav/pages';
	import { salesChannelText } from '$lib/text/sales-channels';

	const channels = new SalesChannelsState();
</script>

<ManageShell manage={channels} filters={channels.filters} title={PAGES.salesChannels.label} description={salesChannelText.description} loadingText={salesChannelText.loading}>
	{#snippet actions()}
		<Button label={salesChannelText.add} icon="plus" variant="primary" compact onclick={() => void goto(salesChannelNewPath())} />
	{/snippet}
	{#snippet children()}
		<SalesChannelsView {channels} />
	{/snippet}
</ManageShell>
