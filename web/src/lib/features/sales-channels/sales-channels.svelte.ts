import { api } from '$lib/api';
import type { SalesChannel } from '$lib/api/types';
import { Filters } from '$lib/components/filter/filters.svelte';
import { BRANCH_SORT } from '$lib/components/table/branch-column';
import { ListSort, sortKeys } from '$lib/components/table/list-sort.svelte';
import { branchList } from '$lib/stores/branch';
import { termText } from '$lib/text/terms';
import { ManageState } from '../manage/manage.svelte';
import { salesChannelColumns } from './columns';

/** Sales sources are kept per branch; the list shows one branch, or every branch while none is picked. */
export class SalesChannelsState extends ManageState<SalesChannel> {
	override readonly tables = ['sales_channels'];
	readonly sort = new ListSort('sumber-penjualan', [...sortKeys(salesChannelColumns), BRANCH_SORT], () => void this.queryChanged());

	readonly filters = new Filters([{ kind: 'select', key: 'cabang', label: termText.branch, options: [] }]);

	get query(): string | null {
		return this.filters.get('cabang');
	}

	protected async fetch(): Promise<void> {
		const outlets = await branchList();
		this.filters.setOptions('cabang', outlets.map((outlet) => ({ value: outlet.id, label: outlet.name })));
		this.items = await api.salesChannels.list(this.sort.param);
		this.total = this.items.length;
	}

	protected label(channel: SalesChannel): string {
		return channel.label;
	}
}
