import { api } from '$lib/api';
import { Filters } from '$lib/components/filter/filters.svelte';
import type { DateRange } from '$lib/date/range';
import { STOCK_TABLES } from '$lib/live/tables';
import { termText } from '$lib/text/terms';
import { ManageState } from '../manage/manage.svelte';
import { reportPresets } from '../report/filters';
import type { SupplierRow } from './columns';

export class SuppliersState extends ManageState<SupplierRow> {
	override readonly tables = STOCK_TABLES;

	readonly filters = new Filters([{ kind: 'date', key: 'rentang', label: termText.range, presets: reportPresets, reach: 'past' }]);

	override get query(): DateRange | null {
		return this.filters.range('rentang');
	}

	protected async fetch(): Promise<void> {
		const range = this.query;
		const rows = await api.ingredientMovements.supplierTotals({ start: range?.from, end: range?.to });
		this.items = rows.map((row) => ({ ...row, id: row.supplier_name }));
		this.total = rows.length;
	}

	protected label(row: SupplierRow): string {
		return row.supplier_name;
	}
}
