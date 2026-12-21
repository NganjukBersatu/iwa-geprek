<script lang="ts">
	import { page } from '$app/state';
	import LossCreate from '$lib/features/ingredient-losses/components/LossCreate.svelte';
	import { KIND_PARAM } from '$lib/features/ingredient-losses/kinds';
</script>

<!-- Jenis dibaca sekali saat form dibuat, jadi pindah dari rusak ke RnD membuat form baru. -->
{#key page.url.searchParams.get(KIND_PARAM)}
	<LossCreate />
{/key}
