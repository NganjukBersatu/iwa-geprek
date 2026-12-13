<script lang="ts">
	import { api } from '$lib/api';
	import type { IngredientMovement, IngredientReceiptLines } from '$lib/api/types';
	import { PAGES, receiptPath } from '$lib/nav/pages';
	import { createText } from '$lib/text/record-detail';
	import RecordCreateView from '../../record-detail/components/RecordCreateView.svelte';
	import { RecordCreateState } from '../../record-detail/record-create.svelte';
	import ReceiptForm from './ReceiptForm.svelte';
	import { ingredientReceiptText } from '$lib/text/ingredient-receipts';
	import { format } from '$lib/text/format';

	type ReceiptSave = { body: IngredientReceiptLines; proof: File | null; outletId: string };

	// Banyaknya pembelian pada simpan terakhir menentukan pesan dan halaman tujuan.
	let saved = 1;

	const create = new RecordCreateState<IngredientMovement, ReceiptSave>({
		create: async ({ body, proof, outletId }) => {
			const records = await api.ingredientMovements.receiveLines(outletId, body);
			saved = records.length;
			// Satu foto nota ditempel pada pembelian pertama.
			const first = records[0] as IngredientMovement;
			return proof ? api.ingredientMovements.uploadProof(first.id, proof) : first;
		},
		name: (movement) => movement.ingredient_name,
		message: (movement) => (saved > 1 ? format(ingredientReceiptText.recordedMany, { count: String(saved), name: movement.ingredient_name }) : ingredientReceiptText.recorded),
		after: (movement) => (saved > 1 ? PAGES.ingredientReceipts.path : receiptPath(movement.id)),
		text: createText('catatan barang masuk')
	});
</script>

<RecordCreateView {create} back={PAGES.ingredientReceipts}>
	{#snippet form(props)}
		<ReceiptForm movement={null} busy={props.busy} error={props.error} fieldErrors={props.fieldErrors} onsave={(body, proof, outletId) => props.onsave({ body: body as IngredientReceiptLines, proof, outletId })} onclose={props.onclose} />
	{/snippet}
</RecordCreateView>
