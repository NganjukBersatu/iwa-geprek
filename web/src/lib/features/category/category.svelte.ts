import { api } from '$lib/api';
import type { CategoryReport, MenuSales } from '$lib/api/types';
import { reportPresets } from '../report/filters';
import { Filters } from '$lib/components/filter/filters.svelte';
import { presetRange, type DateRange } from '$lib/date/range';
import { termText } from '$lib/text/terms';
import { rangeParams, ReportState, type ReportQuery } from '../report/report.svelte';
import { ListSort, sortKeys } from '$lib/components/table/list-sort.svelte';
import { dailyExportColumns, dailyExportRows, menuColumns, menuExportColumns, periodExportRows, unsoldColumns, type DailyExportRow } from './columns';
import type { Exporter } from '$lib/export/table';
import { format } from '$lib/text/format';
import { categoryReportText } from '$lib/text/category-report';

export type UnsoldEmptyReason = 'noMenu' | 'search' | 'hidden' | 'allSold';

// Kunci sendiri supaya bawaan satu hari dan panah hari tidak mengubah rentang laporan lain.
export const CATEGORY_RANGE = 'rentang-kategori';

export class CategoryState extends ReportState<ReportQuery, CategoryReport> {
	readonly menuSort = new ListSort('kategori-produk', sortKeys(menuColumns), () => void this.queryChanged(this.query));
	readonly unsoldSort = new ListSort('kategori-tidak-laku', sortKeys(unsoldColumns), () => void this.queryChanged(this.query));

	view = $state<'table' | 'bars'>('table');
	metric = $state<'qty' | 'revenue'>('qty');

	filters = new Filters([
		{ kind: 'select', key: 'cabang', label: termText.branch, options: [] },
		{ kind: 'date', key: CATEGORY_RANGE, label: termText.range, presets: reportPresets, reach: 'past', empty: 'today' },
		{ kind: 'select', key: 'tampil', label: categoryReportText.unsoldMenus, options: [{ value: 'semua', label: categoryReportText.includeHidden }] }
	]);

	get query(): ReportQuery {
		return { branch: this.filters.get('cabang'), range: this.filters.range(CATEGORY_RANGE) };
	}

	/** Data yang tersimpan masih milik rentang sebelumnya, jadi tidak boleh ditampilkan di bawah tanggal yang baru. */
	get stale(): boolean {
		const chosen: DateRange | null = this.query.range ?? presetRange('today');
		return !!this.data && !!chosen && (this.data.start !== chosen.from || this.data.end !== chosen.to);
	}

	get exporters(): Exporter<DailyExportRow>[] {
		const period = this.periodLabel;
		const { range } = this.query;
		return [
			{ title: format(categoryReportText.exportTitle, { period }), variant: categoryReportText.exportPeriodTotal, columns: menuExportColumns, rows: async () => periodExportRows((await this.fetch(this.query)).menus) },
			{
				title: format(categoryReportText.dailyExportTitle, { period }),
				variant: categoryReportText.exportDaily,
				columns: dailyExportColumns,
				rows: async () => dailyExportRows(await api.reports.dailyCategories(rangeParams(range)))
			}
		];
	}

	menusOf(category: string): MenuSales[] {
		return (this.data?.menus ?? []).filter((menu) => menu.category === category);
	}

	get unsold() {
		const showHidden = this.filters.get('tampil') === 'semua';
		const term = this.search.toLowerCase();
		return (this.data?.unsold ?? []).filter((item) => (showHidden || item.is_available) && (!term || item.name.toLowerCase().includes(term)));
	}

	/** Why the unsold list shows nothing, so each reason says its own thing; null while there is something to show or nothing has loaded. */
	get unsoldEmptyReason(): UnsoldEmptyReason | null {
		if (!this.data || this.unsold.length > 0) return null;
		if (this.data.total_menu_count === 0) return 'noMenu';
		if (this.search) return 'search';
		if (this.data.unsold.length > 0) return 'hidden';
		return 'allSold';
	}

	protected fetch(query: ReportQuery): Promise<CategoryReport> {
		return api.reports.categories({ ...rangeParams(query.range), menu_sort: this.menuSort.param, unsold_sort: this.unsoldSort.param });
	}
}
