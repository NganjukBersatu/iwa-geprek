import { controlText } from '$lib/text/controls';
import { goto } from '$app/navigation';
import { api } from '$lib/api';
import { userMessage } from '$lib/api/user-message';
import type { IngredientCountDetail, StockRow } from '$lib/api/types';
import { toast } from '$lib/components/feedback/toast.svelte';
import { Filters } from '$lib/components/filter/filters.svelte';
import { PAGES } from '$lib/nav/pages';
import { parseNumber } from '$lib/format/number';
import { lineStatus, STATUS_LABELS, type LineStatus } from './columns';
import { termText } from '$lib/text/terms';
import { ingredientCountDetailText } from '$lib/text/ingredient-count-detail';
import { format } from '$lib/text/format';

const INVALID_NUMBER = controlText.countedInvalid;

/** Satu opname tersimpan: angkanya, koreksi jumlah fisik yang ikut mengubah stok, dan pembatalannya. */
export class IngredientCountDetailState {
	detail = $state<IngredientCountDetail | null>(null);
	loading = $state(true);
	error = $state('');
	search = $state('');
	bulk = $state(false);
	edited = $state<Record<string, string>>({});
	cancelling = $state(false);
	busy = $state(false);
	actionError = $state('');

	readonly filters = new Filters([
		{
			kind: 'select',
			key: 'status_hitungan',
			label: termText.status,
			options: (Object.keys(STATUS_LABELS) as LineStatus[]).map((value) => ({ value, label: STATUS_LABELS[value] }))
		}
	]);

	constructor(readonly id: string) {}

	/** Hanya opname terakhir cabang yang bisa diubah atau dibatalkan. */
	get latest(): boolean {
		return this.detail?.latest ?? false;
	}

	get rows(): StockRow[] {
		return this.detail?.report.rows ?? [];
	}

	get visibleRows(): StockRow[] {
		const query = this.search.trim().toLowerCase();
		const status = this.filters.get('status_hitungan');
		return this.rows.filter((row) => (!query || row.name.toLowerCase().includes(query)) && (!status || lineStatus(row) === status));
	}

	get countedTotal(): number {
		return this.rows.filter((row) => row.counted !== null).length;
	}

	get differenceTotal(): number {
		return this.rows.filter((row) => lineStatus(row) === 'difference').length;
	}

	get matchTotal(): number {
		return this.rows.filter((row) => lineStatus(row) === 'match').length;
	}

	get editedCount(): number {
		return Object.values(this.edited).filter((text) => text.trim() !== '').length;
	}

	async load(): Promise<void> {
		this.loading = true;
		this.error = '';
		try {
			this.detail = await api.ingredientCounts.detail(this.id);
		} catch (error) {
			this.error = userMessage(error, ingredientCountDetailText.loadFailed);
		} finally {
			this.loading = false;
		}
	}

	/** Reloads quietly after a signal: what the screen shows stays until the new figures are in. */
	async refresh(): Promise<void> {
		try {
			this.detail = await api.ingredientCounts.detail(this.id);
		} catch {
			// The figures on screen stay; the next signal or a reload tries again.
		}
	}

	private async attempt<T>(work: () => Promise<T>, fallback: string): Promise<T | null> {
		this.busy = true;
		this.actionError = '';
		try {
			return await work();
		} catch (error) {
			this.actionError = userMessage(error, fallback);
			return null;
		} finally {
			this.busy = false;
		}
	}

	private async apply(lines: { ingredient_id: string; counted: string }[], message: string): Promise<boolean> {
		const result = await this.attempt(() => api.ingredientCounts.setLines(this.id, { lines }), ingredientCountDetailText.saveFailed);
		if (!result) return false;
		this.detail = result;
		toast.show(message);
		return true;
	}

	startBulk(): void {
		this.actionError = '';
		this.edited = {};
		this.bulk = true;
	}

	stopBulk(): void {
		this.bulk = false;
		this.edited = {};
		this.actionError = '';
	}

	async saveBulk(): Promise<void> {
		const lines: { ingredient_id: string; counted: string }[] = [];
		for (const [ingredientId, text] of Object.entries(this.edited)) {
			if (!text.trim()) continue;
			const value = parseNumber(text);
			if (value === null || value < 0) {
				this.actionError = INVALID_NUMBER;
				return;
			}
			const current = this.rows.find((row) => row.ingredient_id === ingredientId)?.counted;
			if (current !== null && current !== undefined && Number(current) === value) continue;
			lines.push({ ingredient_id: ingredientId, counted: String(value) });
		}
		if (lines.length === 0) {
			this.actionError = ingredientCountDetailText.nothingChanged;
			return;
		}
		if (await this.apply(lines, format(ingredientCountDetailText.countedUpdatedCount, { count: lines.length }))) this.stopBulk();
	}

	askCancel(): void {
		this.actionError = '';
		this.cancelling = true;
	}

	async confirmCancel(): Promise<void> {
		const done = await this.attempt(() => api.ingredientCounts.cancel(this.id), ingredientCountDetailText.cancelFailed);
		if (done === null) return;
		this.cancelling = false;
		toast.show(ingredientCountDetailText.cancelled);
		await goto(PAGES.ingredientCounts.path);
	}

	closeDialogs(): void {
		this.cancelling = false;
		this.actionError = '';
	}
}
