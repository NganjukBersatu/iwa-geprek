<script lang="ts">
	import type { Snippet } from 'svelte';
	import { RANGE_FILTER } from '$lib/features/attendance-list/params';
	import { forgetRangeOutside } from '$lib/nav/forget-range';
	import { PAGES } from '$lib/nav/pages';

	let { children }: { children: Snippet } = $props();

	forgetRangeOutside(PAGES.attendance.path, RANGE_FILTER);
</script>

{@render children()}
