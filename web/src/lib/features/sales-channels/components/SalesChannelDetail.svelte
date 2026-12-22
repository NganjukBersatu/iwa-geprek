<script lang="ts">
	import { untrack } from 'svelte';
	import { api } from '$lib/api';
	import type { SalesChannel, SalesChannelUpdate } from '$lib/api/types';
	import Button from '$lib/components/button/Button.svelte';
	import Badge from '$lib/components/card/Badge.svelte';
	import Banner from '$lib/components/card/Banner.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import FigureList from '$lib/components/card/FigureList.svelte';
	import ConfirmDialog from '$lib/components/dialog/ConfirmDialog.svelte';
	import { PAGES } from '$lib/nav/pages';
	import { format } from '$lib/text/format';
	import { recordText } from '$lib/text/record-detail';
	import { salesChannelText } from '$lib/text/sales-channels';
	import { termText } from '$lib/text/terms';
	import RecordDetailView from '../../record-detail/components/RecordDetailView.svelte';
	import { RecordDetailState } from '../../record-detail/record-detail.svelte';
	import { channelStatus, commissionText, externalRefText, isStore, kindText, markupText, percentText, rupiahText } from '../columns';
	import { announceSave } from '../save-notice';
	import SalesChannelForm from './SalesChannelForm.svelte';
	import SalesChannelPrices from './SalesChannelPrices.svelte';

	let { id }: { id: string } = $props();

	async function save(channel: SalesChannel, body: SalesChannelUpdate): Promise<SalesChannel> {
		const saved = await api.salesChannels.update(channel, body);
		announceSave(saved);
		return saved.channel;
	}

	const detail = new RecordDetailState<SalesChannel, SalesChannelUpdate, null>(untrack(() => id), {
		load: (channelId) => api.salesChannels.detail(channelId),
		update: save,
		name: (channel) => channel.label,
		text: recordText('sumber penjualan', PAGES.salesChannels.label)
	});

	// Menonaktifkan ditanyakan dulu karena kasir langsung kehilangan pilihan ini.
	let deactivating = $state<SalesChannel | null>(null);

	function setActive(active: boolean): void {
		void detail.change((current) => save(current, { is_active: active, all_branches: false }), salesChannelText.statusChangeFailed);
	}

	function uploadLogo(channel: SalesChannel, file: File): void {
		void detail.change((current) => api.salesChannels.uploadLogo(current, file), salesChannelText.logoUploadFailed);
	}

	function removeLogo(): void {
		void detail.change((current) => api.salesChannels.removeLogo(current), salesChannelText.logoRemoveFailed);
	}

	function confirmDeactivate(): void {
		deactivating = null;
		setActive(false);
	}
</script>

<RecordDetailView
	{detail}
	back={PAGES.salesChannels}
	trail={(channel) => [{ label: PAGES.salesChannels.label, href: PAGES.salesChannels.path }, { label: channel.label }]}
	tables={['sales_channels']}
	title={(channel) => channel.label}
	description={(channel) => channel.outlet_name}
>
	{#snippet badge(channel)}
		{@const status = channelStatus(channel)}
		<Badge tone={status.tone}><i class="ti ti-{status.icon}" aria-hidden="true"></i>{status.label}</Badge>
	{/snippet}
	{#snippet extraActions(channel)}
		{#if !isStore(channel)}
			<Button
				label={channel.is_active ? salesChannelText.deactivate : salesChannelText.activate}
				icon={channel.is_active ? 'eye-off' : 'eye'}
				variant="tertiary"
				tuck
				disabled={detail.busy}
				onclick={() => (channel.is_active ? (deactivating = channel) : setActive(true))}
			/>
		{/if}
	{/snippet}
	{#snippet body(channel)}
		<div class="flex flex-col gap-4 tablet:gap-6">
			{#if isStore(channel)}
				<Banner tone="info" icon="info-circle">{salesChannelText.storeLocked}</Banner>
			{/if}
			<Card>
				<div class="grid gap-5 tablet:grid-cols-2">
					<FigureList
						title={salesChannelText.source}
						figures={[
							{ label: termText.name, value: channel.label },
							{ label: salesChannelText.kind, value: kindText(channel) },
							{ label: termText.branch, value: channel.outlet_name },
							{ label: termText.status, value: channelStatus(channel).label }
						]}
					/>
					<FigureList
						title={salesChannelText.priceSection}
						figures={[
							{ label: salesChannelText.markup, value: markupText(channel) },
							{ label: salesChannelText.rounding, value: rupiahText(channel.price_rounding) },
							{ label: salesChannelText.includesRestaurantTax, value: channel.includes_restaurant_tax ? termText.yes : termText.no },
							{ label: salesChannelText.externalRef, value: externalRefText(channel) },
							{ label: salesChannelText.sortOrder, value: String(channel.position + 1) }
						]}
					/>
					<FigureList
						title={salesChannelText.feeSection}
						figures={[
							{ label: salesChannelText.commission, value: commissionText(channel) },
							{ label: salesChannelText.commissionTaxPercent, value: percentText(channel.commission_tax_percent) },
							{ label: salesChannelText.fixedFee, value: rupiahText(channel.fixed_fee) }
						]}
					/>
					<div class="flex flex-col gap-2">
						<p class="text-sm font-semibold text-brand-ink">{salesChannelText.logo}</p>
						{#if channel.logo_url}
							<img src={channel.logo_url} alt={format(salesChannelText.logoOf, { name: channel.label })} class="size-16 rounded-md border border-brand-line object-contain" />
						{:else}
							<p class="text-sm text-brand-muted">{salesChannelText.noLogo}</p>
						{/if}
					</div>
				</div>
			</Card>
			{#if !isStore(channel)}
				<SalesChannelPrices {channel} onsaved={() => void detail.refresh()} />
			{/if}
		</div>
	{/snippet}
	{#snippet form(props)}
		<SalesChannelForm
			channel={props.record}
			busy={props.busy}
			error={props.error}
			fieldErrors={props.fieldErrors}
			onsave={(body) => props.onsave(body as SalesChannelUpdate)}
			onupload={(file) => props.record && uploadLogo(props.record, file)}
			onremovelogo={removeLogo}
			onclose={props.onclose}
		/>
	{/snippet}
</RecordDetailView>

<ConfirmDialog
	open={deactivating !== null}
	title={format(salesChannelText.deactivateTitle, { name: deactivating?.label ?? '' })}
	confirmLabel={salesChannelText.deactivate}
	busy={detail.busy}
	onconfirm={confirmDeactivate}
	oncancel={() => (deactivating = null)}
>
	{format(salesChannelText.deactivateNote, { branch: deactivating?.outlet_name ?? '' })}
</ConfirmDialog>
