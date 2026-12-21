<script lang="ts">
	import { goto } from '$app/navigation';
	import Badge from '$lib/components/card/Badge.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import { BRANCH_SORT, withBranchColumn } from '$lib/components/table/branch-column';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import { salesChannelPath } from '$lib/nav/pages';
	import { emptyText } from '$lib/text/empty';
	import { salesChannelText } from '$lib/text/sales-channels';
	import { channelStatus, salesChannelColumns } from '../columns';
	import type { SalesChannelsState } from '../sales-channels.svelte';

	let { channels }: { channels: SalesChannelsState } = $props();

	const columns = $derived(withBranchColumn(salesChannelColumns, channels.filters.allBranches, BRANCH_SORT));
</script>

{#if channels.actionError}
	<Banner tone="danger" icon="alert-triangle">{channels.actionError}</Banner>
{/if}

<Card flush>
	<CardHeader divided title={salesChannelText.sources} description={salesChannelText.listDescription} />
	{#if channels.items.length === 0}
		<Notice title={emptyText.salesChannels.title} text={emptyText.salesChannels.text} />
	{:else}
		<DataTable sort={channels.sort} {columns} rows={channels.items} rowKey={(row) => row.id} trailing="status" loading={channels.loading} onopen={(row) => void goto(salesChannelPath(row.id))}>
			{#snippet cell(row, column)}
				{#if column.key === 'status'}
					{@const status = channelStatus(row)}
					<Badge tone={status.tone}><i class="ti ti-{status.icon}" aria-hidden="true"></i>{status.label}</Badge>
				{:else}
					{column.value(row)}
				{/if}
			{/snippet}
		</DataTable>
	{/if}
</Card>
