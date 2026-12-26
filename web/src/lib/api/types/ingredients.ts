import type { Schemas } from '../contract';

export type Ingredient = Schemas['IngredientOut'];
export type IngredientCreate = Schemas['IngredientCreateIn'];
export type IngredientBranchCreate = Schemas['IngredientBranchCreateIn'];
export type IngredientBranchUpdate = Schemas['IngredientBranchUpdateIn'];
// Ubah massal memakai isian yang sama tanpa koreksi stok, yang hanya ada di ubah satu bahan.
export type IngredientUpdate = Omit<IngredientBranchUpdate, 'counted' | 'stock_note' | 'record_fix' | 'fixes_last_change'>;
export type IngredientOptions = Schemas['IngredientOptionsOut'];
export type IngredientImpact = Schemas['ImpactOut'];
export type IngredientEverywhere = Schemas['IngredientEverywhereOut'];
export type CatalogEntry = Schemas['CatalogEntryOut'];
export type CatalogLink = Schemas['CatalogLinkIn'];
