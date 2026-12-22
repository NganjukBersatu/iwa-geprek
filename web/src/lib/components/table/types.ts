export type Column<T> = {
	key: string;
	label: string;
	value: (row: T) => string;
	align?: 'left' | 'right';
	class?: (row: T) => string;
	/** The key the server orders this column by; a column without one cannot be sorted. */
	sort?: string;
	/** On a phone a row shows only its brief columns until tapped; a table without any shows them all. */
	brief?: true;
	/** The cell holds an input, so a phone shows the column even while its value is empty. */
	input?: true;
};
