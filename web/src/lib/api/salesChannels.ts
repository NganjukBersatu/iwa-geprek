import { inBranch, patch, post, put, request, toQuery, upload } from './http';
import type { SalesChannel, SalesChannelCreate, SalesChannelMenuPrice, SalesChannelPricesSave, SalesChannelPricesSaved, SalesChannelSaved, SalesChannelUpdate } from './types';

const BASE = '/web/management/sales-channels';

export const salesChannelsApi = {
	list: (sort?: string): Promise<SalesChannel[]> => request(`${BASE}?${toQuery({ sort })}`),
	detail: (id: string): Promise<SalesChannel> => request(`${BASE}/${id}`),
	create: (outletId: string, body: SalesChannelCreate): Promise<SalesChannelSaved> => post(inBranch(BASE, outletId), body),
	update: (channel: SalesChannel, body: SalesChannelUpdate): Promise<SalesChannelSaved> => patch(`${BASE}/${channel.id}`, body),
	prices: (channel: SalesChannel): Promise<SalesChannelMenuPrice[]> => request(`${BASE}/${channel.id}/prices`),
	savePrices: (channel: SalesChannel, body: SalesChannelPricesSave): Promise<SalesChannelPricesSaved> => put(`${BASE}/${channel.id}/prices`, body),
	uploadLogo: (channel: SalesChannel, file: Blob): Promise<SalesChannel> => upload(`${BASE}/${channel.id}/logo`, 'file', file),
	removeLogo: (channel: SalesChannel): Promise<SalesChannel> => request(`${BASE}/${channel.id}/logo`, { method: 'DELETE' })
};
