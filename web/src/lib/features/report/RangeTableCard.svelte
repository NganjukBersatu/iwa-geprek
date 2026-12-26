<script lang="ts" generics="T">
	import Button from '$lib/components/button/Button.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import Notice from '$lib/components/card/Notice.svelte';
	import DataTable from '$lib/components/table/DataTable.svelte';
	import type { Column } from '$lib/components/table/types';
	import { userMessage } from '$lib/api/user-message';
	import { live } from '$lib/live/live';
	import { SALES_TABLES } from '$lib/live/tables';
	import { whenChanged } from '$lib/stores/when-changed.svelte';
	import { actionText } from '$lib/text/actions';
	import { channelDiscountReportText } from '$lib/text/channel-discount-report';
	import { onMount } from 'svelte';
	import { rangeParams, type ReportQuery } from './report.svelte';

	let {
		query,
		title,
		description,
		empty,
		columns,
		rowKey,
		trailing,
		fetchRows
	}: {
		query: ReportQuery;
		title: string;
		description: string;
		empty: string;
		columns: Column<T>[];
		rowKey: (row: T) => string;
		trailing: string;
		fetchRows: (params: { start?: string; end?: string }) => Promise<T[]>;
	} = $props();

	let rows = $state<T[] | null>(null);
	let error = $state('');
	let token = 0;

	async function load(next: ReportQuery = query, quiet = false): Promise<void> {
		const mine = ++token;
		if (!quiet) {
			rows = null;
			error = '';
		}
		try {
			const found = await fetchRows(rangeParams(next.range));
			if (mine === token) rows = found;
		} catch (failure) {
			if (mine === token && !quiet) error = userMessage(failure, channelDiscountReportText.loadFailed);
		}
	}

	whenChanged(() => query, (next) => void load(next));

	onMount(() => live.on(SALES_TABLES, () => void load(query, true)));
</script>

{#if error}
	<Banner tone="danger" icon="alert-triangle" {title}>
		{error}
		{#snippet action()}
			<Button label={actionText.retry} onclick={() => void load()} />
		{/snippet}
	</Banner>
{:else}
	<Card flush>
		<CardHeader divided {title} {description} />
		{#if rows === null}
			<Notice loading text={title} />
		{:else if rows.length === 0}
			<Notice text={empty} />
		{:else}
			<DataTable {columns} {rows} {rowKey} {trailing} />
		{/if}
	</Card>
{/if}
