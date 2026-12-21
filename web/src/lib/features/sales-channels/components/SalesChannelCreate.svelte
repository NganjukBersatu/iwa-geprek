<script lang="ts">
	import { api } from '$lib/api';
	import type { SalesChannel, SalesChannelCreate } from '$lib/api/types';
	import { PAGES, salesChannelPath } from '$lib/nav/pages';
	import { createText } from '$lib/text/record-detail';
	import RecordCreateView from '../../record-detail/components/RecordCreateView.svelte';
	import { RecordCreateState } from '../../record-detail/record-create.svelte';
	import { announceSave } from '../save-notice';
	import SalesChannelForm from './SalesChannelForm.svelte';

	type ChannelSave = { body: SalesChannelCreate; outletId: string };

	const create = new RecordCreateState<SalesChannel, ChannelSave>({
		create: async ({ body, outletId }) => {
			const saved = await api.salesChannels.create(outletId, body);
			announceSave(saved);
			return saved.channel;
		},
		name: (channel) => channel.label,
		after: (channel) => salesChannelPath(channel.id),
		text: createText('sumber penjualan')
	});
</script>

<RecordCreateView {create} back={PAGES.salesChannels}>
	{#snippet form(props)}
		<SalesChannelForm
			channel={null}
			busy={props.busy}
			error={props.error}
			fieldErrors={props.fieldErrors}
			onsave={(body, outletId) => props.onsave({ body: body as SalesChannelCreate, outletId })}
			onupload={() => undefined}
			onremovelogo={() => undefined}
			onclose={props.onclose}
		/>
	{/snippet}
</RecordCreateView>
