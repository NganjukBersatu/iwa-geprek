import { del, inBranch, post, put, request, toQuery } from './http';
import type {
	IngredientCount,
	IngredientCountClose,
	IngredientCountDraft,
	IngredientCountDraftLines,
	IngredientCountDetail,
	IngredientCountLines,
	StockReport
} from './types';

const BASE = '/web/management/ingredient-counts';

export const ingredientCountsApi = {
	list: (sort?: string, source?: string): Promise<IngredientCount[]> => request(`${BASE}?${toQuery({ sort, source })}`),
	detail: (id: string): Promise<IngredientCountDetail> => request(`${BASE}/${id}`),
	draft: (outletId: string): Promise<IngredientCountDraft> => request(inBranch(`${BASE}/draft`, outletId)),
	saveDraft: (outletId: string, body: IngredientCountDraftLines): Promise<void> => put(inBranch(`${BASE}/draft`, outletId), body),
	sheet: (outletId: string, sort?: string): Promise<StockReport> => request(inBranch(`${BASE}/sheet?${toQuery({ sort })}`, outletId)),
	close: (outletId: string, body: IngredientCountClose): Promise<IngredientCountDetail> => post(inBranch(BASE, outletId), body),
	setLines: (id: string, body: IngredientCountLines): Promise<IngredientCountDetail> => put(`${BASE}/${id}/lines`, body),
	cancel: (id: string): Promise<void> => del(`${BASE}/${id}`)
};
