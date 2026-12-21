export type FieldKind = 'text' | 'number' | 'select' | 'toggle' | 'date';

export type FieldOption = { value: string; label: string };

export type Field = {
	key: string;
	label: string;
	kind?: FieldKind;
	options?: FieldOption[];
	required?: boolean;
	placeholder?: string;
	yes?: string;
	no?: string;
};

/** Satuan yang bisa dipilih untuk sebuah jumlah: satuan sekelompok (dimension sama) bisa dikonversi lewat base_factor. */
export type UnitChoice = { id: string; name: string; dimension?: string | null; base_factor?: string | null };
