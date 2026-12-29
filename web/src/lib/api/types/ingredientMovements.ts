import type { Schemas } from '../contract';

export type IngredientMovement = Schemas['MovementOut'];
export type IngredientMovementPage = Schemas['MovementPageOut'];
export type SupplierTotal = Schemas['SupplierTotalOut'];
export type IngredientReceipt = Schemas['ReceiptIn'];
export type IngredientReceiptLines = Schemas['ReceiptLinesIn'];
export type IngredientMovementUpdate = Schemas['MovementUpdateIn'];
export type IngredientWaste = Schemas['WasteIn'];
export type IngredientTrial = Schemas['TrialIn'];
export type IngredientDailyUse = Schemas['DailyUseIn'];
export type IngredientDailyUseState = Schemas['DailyUseStateOut'];
export type WasteCause = Schemas['CauseOut'];
export type IngredientCardChange = Schemas['CardChangeOut'];
export type IngredientCardChangePage = Schemas['CardChangePageOut'];
