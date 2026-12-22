import { getContext, setContext, untrack } from 'svelte';
import { MediaQuery } from 'svelte/reactivity';
import type { Action } from './types';

const KEY = Symbol('button-row');
/** Grup berisi paling banyak dua atau tiga aksi; mulai angka ini baris dilipat di HP (6.8.2.3). */
const FOLD_FROM = 3;

/** What one button tells its row; read live, so a changed label or state follows. */
export type RowEntry = {
	readonly primary?: boolean;
	/** Known by its icon alone, such as the filter funnel. */
	readonly iconic?: boolean;
	/** The menu that takes in the folded buttons. */
	readonly menu?: boolean;
	/** The menu the row adds by itself; it is not one of the page's buttons. */
	readonly filler?: boolean;
	/** Set on a less-used button: on a phone it moves into the menu. */
	readonly tucked?: Action;
};

class ButtonRowState {
	readonly #tabletUp = new MediaQuery('min-width: 40rem');
	#entries = $state.raw<readonly RowEntry[]>([]);

	readonly folded = $derived(this.#entries.filter((entry) => !entry.filler).length >= FOLD_FROM && this.#entries.some((entry) => entry.iconic || entry.tucked));
	readonly hasPrimary = $derived(this.#entries.some((entry) => entry.primary));
	readonly hasMenu = $derived(this.#entries.some((entry) => entry.menu && !entry.filler));
	readonly tucked = $derived<Action[]>(this.folded && !this.#tabletUp.current ? this.#entries.flatMap((entry) => (entry.tucked ? [entry.tucked] : [])) : []);

	add(entry: RowEntry): () => void {
		this.#entries = [...this.#entries, entry];
		return () => {
			this.#entries = this.#entries.filter((item) => item !== entry);
		};
	}
}

export function createButtonRow(): ButtonRowState {
	return setContext(KEY, new ButtonRowState());
}

/** Joins the row around this button; undefined for a button that stands outside any row. */
export function joinButtonRow(entry: RowEntry): ButtonRowState | undefined {
	const row = getContext<ButtonRowState | undefined>(KEY);
	$effect(() => untrack(() => row?.add(entry)));
	return row;
}
