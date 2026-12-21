<script lang="ts">
	import { page } from '$app/state';
	import SalesChannelDetail from '$lib/features/sales-channels/components/SalesChannelDetail.svelte';
</script>

<SalesChannelDetail id={page.params['id'] as string} />
