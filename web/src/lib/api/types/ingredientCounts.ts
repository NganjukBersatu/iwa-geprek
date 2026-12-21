import type { Schemas } from '../contract';

export type IngredientCount = Schemas['CountOut'];
export type IngredientCountDetail = Schemas['CountDetailOut'];
export type IngredientCountDraft = Schemas['CountDraftOut'];
export type IngredientCountDraftLines = Schemas['CountDraftIn'];
export type IngredientCountLines = Schemas['CountLinesIn'];
/** Only the bulk route takes this body, so the contract does not describe it. */
export type IngredientCountClose = Schemas['CountCloseIn'];
