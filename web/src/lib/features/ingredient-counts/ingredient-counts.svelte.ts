import { controlText } from '$lib/text/controls';
import { api } from '$lib/api';
import { userMessage } from '$lib/api/user-message';
import type { IngredientCount, StockReport } from '$lib/api/types';
import { access } from '$lib/auth/access.svelte';
import { toast } from '$lib/components/feedback/toast.svelte';
import { formatDateTime, formatTime } from '$lib/format/datetime';
import { Filters } from '$lib/components/filter/filters.svelte';
import { STOCK_TABLES } from '$lib/live/tables';
import { numberInput, parseNumber } from '$lib/format/number';
import { ManageState } from '../manage/manage.svelte';
import { branchList } from '$lib/stores/branch';
import { ListSort, sortKeys } from '$lib/components/table/list-sort.svelte';
import { historyColumns, sheetColumns } from './columns';
import { termText } from '$lib/text/terms';
import { ingredientCountText } from '$lib/text/ingredient-counts';

/** Typing is saved as a draft this long after the last keystroke, so a closed screen or a dead tablet loses at most a moment of it. */
const DRAFT_DELAY_MILLIS = 700;
/** Sama dengan batas catatan opname di backend (MAX_NOTE_LENGTH). */
export const NOTE_MAX_LENGTH = 1000;

export class IngredientCountsState extends ManageState<IngredientCount> {
	override readonly tables = [...STOCK_TABLES, 'ingredient_counts', 'ingredient_count_lines'];
	readonly sheetSort = new ListSort('opname-lembar', sortKeys(sheetColumns), () => void this.load());
	readonly historySort = new ListSort('opname-riwayat', sortKeys(historyColumns), () => void this.load());

	readonly filters = new Filters([
		{ kind: 'select', key: 'cabang', label: termText.branch, options: [] },
		{ kind: 'select', key: 'sumber_opname', label: ingredientCountText.source, options: [{ value: 'web', label: ingredientCountText.sourceWeb }, { value: 'tablet', label: ingredientCountText.sourceTablet }] }
	]);

	outlets = $state<{ id: string; name: string }[]>([]);
	/** The branch picked on the sheet while the filter covers every branch. */
	sheetBranch = $state('');
	sheet = $state<StockReport | null>(null);
	counted = $state<Record<string, string>>({});
	note = $state('');
	problem = $state('');
	closing = $state(false);
	/** Kolom jumlah fisik hanya tampil setelah Ubah ditekan; halaman selalu terbuka tanpa mode ubah. */
	editing = $state(false);
	/** When the draft was last saved on this screen, and why it could not be. */
	draftSavedAt = $state('');
	draftProblem = $state('');

	override get query(): { branch: string | null; source: string | null } {
		return { branch: this.filters.get('cabang'), source: this.filters.get('sumber_opname') };
	}

	/** Pemegang stok.opname mengisi jumlah fisik dan menyimpan; yang lain hanya membaca lembarnya. */
	get canCount(): boolean {
		return access.allows('count_stock');
	}

	/** The branch the sheet is written to: the filter's, the one picked on the sheet, or the only branch there is. */
	get branch(): string {
		const only = this.outlets.length === 1 ? (this.outlets[0]?.id ?? '') : '';
		return this.filters.get('cabang') ?? (this.sheetBranch || only);
	}

	get filled(): number {
		return Object.values(this.counted).filter((text) => text.trim() !== '').length;
	}

	private dirty = new Set<string>();
	private draftTimer: ReturnType<typeof setTimeout> | undefined;
	private draftBranch = '';

	/** One typed figure: shown now, saved to the draft a moment later. */
	type(ingredientId: string, text: string): void {
		this.counted[ingredientId] = text;
		this.dirty.add(ingredientId);
		clearTimeout(this.draftTimer);
		this.draftTimer = setTimeout(() => void this.flush(), DRAFT_DELAY_MILLIS);
	}

	/** Saves the figures typed since the last save; one that is not a number yet is left for when it is. */
	async flush(): Promise<void> {
		clearTimeout(this.draftTimer);
		// Hitungan milik cabang yang drafnya dimuat, walaupun filter cabang baru saja diganti.
		const branch = this.draftBranch || this.branch;
		if (!branch || this.dirty.size === 0) return;
		const lines: { ingredient_id: string; counted: string | null }[] = [];
		const sent = [...this.dirty];
		for (const ingredientId of sent) {
			const text = (this.counted[ingredientId] ?? '').trim();
			if (text === '') {
				lines.push({ ingredient_id: ingredientId, counted: null });
				continue;
			}
			const value = parseNumber(text);
			if (value !== null && value >= 0) lines.push({ ingredient_id: ingredientId, counted: String(value) });
		}
		this.dirty.clear();
		if (lines.length === 0) return;
		try {
			await api.ingredientCounts.saveDraft(branch, { lines });
			this.draftSavedAt = formatTime(new Date().toISOString());
			this.draftProblem = '';
		} catch (error) {
			for (const ingredientId of sent) this.dirty.add(ingredientId);
			this.draftProblem = userMessage(error, ingredientCountText.draftNotSaved);
		}
	}

	/** Brings back what was typed before on any screen for this branch, without overwriting what is typed here. */
	private async loadDraft(branch: string): Promise<void> {
		if (this.draftBranch === branch) return;
		this.draftBranch = branch;
		try {
			const draft = await api.ingredientCounts.draft(branch);
			for (const line of draft.lines) {
				if (this.counted[line.ingredient_id] === undefined) this.counted[line.ingredient_id] = numberInput(line.counted);
			}
			if (draft.lines.length > 0) this.draftSavedAt = formatTime(draft.lines.reduce((latest, line) => (line.updated_at > latest ? line.updated_at : latest), ''));
		} catch (error) {
			this.draftBranch = '';
			this.draftProblem = userMessage(error, ingredientCountText.draftLoadFailed);
		}
	}

	protected async fetch(): Promise<void> {
		const token = this.token;
		this.outlets = await branchList();
		this.filters.setOptions('cabang', this.outlets.map((outlet) => ({ value: outlet.id, label: outlet.name })));
		this.items = await api.ingredientCounts.list(this.historySort.param, this.filters.get('sumber_opname') ?? undefined);
		// Muat yang lebih baru sudah berjalan: hasil lama tidak boleh menimpanya.
		if (token !== this.token) return;
		this.total = this.items.length;
		const branch = this.branch;
		if (this.draftBranch && this.draftBranch !== branch) await this.forgetTyping();
		this.sheet = branch ? await api.ingredientCounts.sheet(branch, this.sheetSort.param) : null;
		if (this.sheet && branch && this.canCount) await this.loadDraft(branch);
	}

	protected label(count: IngredientCount): string {
		return formatDateTime(count.created_at);
	}

	/** Difference of one typed count against the system stock; null while nothing is typed. */
	difference(ingredientId: string, closing: string): number | null {
		const typed = this.counted[ingredientId]?.trim();
		if (!typed) return null;
		const value = parseNumber(typed);
		return value === null ? null : value - Number(closing);
	}

	/** Another branch starts its typing over; what was typed for the previous one stays in its draft. */
	private async forgetTyping(): Promise<void> {
		await this.flush();
		this.counted = {};
		this.dirty.clear();
		this.draftBranch = '';
		this.draftSavedAt = '';
		this.editing = false;
	}

	changeSheetBranch(): void {
		void this.load(true);
	}

	/** Hitungan saat Ubah ditekan, supaya Batal mengubah bisa mengembalikannya. */
	private before: Record<string, string> = {};

	startEditing(): void {
		if (this.editing) return;
		this.before = { ...this.counted };
		this.editing = true;
	}

	finishEditing(): void {
		this.editing = false;
	}

	/** Mengembalikan jumlah fisik ke keadaan sebelum Ubah ditekan, termasuk drafnya, lalu menutup kolomnya. */
	cancelEditing(): void {
		const ids = new Set([...Object.keys(this.counted), ...Object.keys(this.before)]);
		for (const ingredientId of ids) {
			const old = this.before[ingredientId] ?? '';
			if ((this.counted[ingredientId] ?? '') !== old) this.type(ingredientId, old);
		}
		void this.flush();
		this.problem = '';
		this.editing = false;
	}

	/** Tombol tidak dimatikan; tanpa satu pun jumlah fisik terisi, pengguna diberi tahu apa yang harus diisi. */
	askClose(): boolean {
		if (this.filled === 0) {
			// Kolom jumlah fisik dibuka supaya pengguna langsung tahu di mana mengisinya.
			this.startEditing();
			this.problem = ingredientCountText.countRequiredToClose;
			return false;
		}
		this.problem = '';
		this.closing = true;
		return true;
	}

	async close(): Promise<void> {
		const branch = this.branch;
		if (!branch) return;
		const lines: { ingredient_id: string; counted: string }[] = [];
		for (const [ingredientId, text] of Object.entries(this.counted)) {
			if (!text.trim()) continue;
			const value = parseNumber(text);
			if (value === null || value < 0) {
				this.problem = controlText.countedInvalid;
				this.closing = false;
				return;
			}
			lines.push({ ingredient_id: ingredientId, counted: String(value) });
		}
		if (lines.length === 0) {
			this.problem = ingredientCountText.countedRequired;
			this.closing = false;
			return;
		}
		this.problem = '';
		clearTimeout(this.draftTimer);
		const done = await this.attempt(() => api.ingredientCounts.close(branch, { note: this.note.trim() || null, lines }), ingredientCountText.closeFailed);
		if (!done) return;
		this.closing = false;
		this.editing = false;
		this.counted = {};
		this.dirty.clear();
		this.draftBranch = '';
		this.draftSavedAt = '';
		this.note = '';
		toast.show(ingredientCountText.closed);
		await this.refresh();
	}

	closeDialogs(): void {
		this.closing = false;
		this.actionError = '';
	}
}
