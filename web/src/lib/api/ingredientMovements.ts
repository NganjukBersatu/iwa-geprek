import { bulkApi } from './bulk';
import { del, inBranch, patch, post, request, toQuery, upload, type SortParam } from './http';
import type { SupplierTotal, IngredientCardChangePage, IngredientMovement, IngredientMovementPage, IngredientMovementUpdate, IngredientReceipt, IngredientReceiptLines, IngredientTrial, IngredientDailyUse, IngredientDailyUseState, IngredientWaste, WasteCause } from './types';

const BASE = '/web/management/ingredient-movements';

export type IngredientCardChangeParams = { card_id?: string; ingredient_id?: string; action?: 'update' | 'delete'; page?: number; size?: number };

export type IngredientMovementParams = SortParam & { kind?: string; ingredient_id?: string; supplier?: string; start?: string; end?: string; search?: string; page?: number; size?: number };

export const ingredientMovementsApi = {
	list: (params: IngredientMovementParams): Promise<IngredientMovementPage> => request(`${BASE}?${toQuery(params)}`),
	detail: (id: string): Promise<IngredientMovement> => request(`${BASE}/${id}`),
	changes: (params: IngredientCardChangeParams): Promise<IngredientCardChangePage> => request(`${BASE}/changes?${toQuery(params)}`),
	supplierTotals: (params: { start?: string; end?: string }): Promise<SupplierTotal[]> => request(`${BASE}/supplier-totals?${toQuery(params)}`),
	suppliers: (outletId: string): Promise<string[]> => request(inBranch(`${BASE}/suppliers`, outletId)),
	causes: (): Promise<WasteCause[]> => request(`${BASE}/causes`),
	usageCauses: (): Promise<WasteCause[]> => request(`${BASE}/usage-causes`),
	dailyUseState: (outletId: string, ingredientId: string): Promise<IngredientDailyUseState> =>
		request(inBranch(`${BASE}/daily-uses/state?ingredient_id=${encodeURIComponent(ingredientId)}`, outletId)),
	recordWaste: (outletId: string, body: IngredientWaste): Promise<IngredientMovement> => post(inBranch(`${BASE}/waste`, outletId), body),
	recordTrial: (outletId: string, body: IngredientTrial): Promise<IngredientMovement> => post(inBranch(`${BASE}/trials`, outletId), body),
	recordDailyUse: (outletId: string, body: IngredientDailyUse): Promise<IngredientMovement> => post(inBranch(`${BASE}/daily-uses`, outletId), body),
	receiveLines: (outletId: string, body: IngredientReceiptLines): Promise<IngredientMovement[]> => post(inBranch(`${BASE}/receipts/lines`, outletId), body),
	update: (id: string, body: IngredientMovementUpdate): Promise<IngredientMovement> => patch(`${BASE}/${id}`, body),
	remove: (id: string): Promise<void> => del(`${BASE}/${id}`),
	uploadProof: (id: string, file: Blob): Promise<IngredientMovement> => upload(`${BASE}/${id}/proof`, 'file', file),
	bulk: bulkApi<IngredientReceipt, never>(BASE),
	wasteBulk: bulkApi<IngredientWaste, never>(`${BASE}/waste`),
	trialBulk: bulkApi<IngredientTrial, never>(`${BASE}/trials`)
};
