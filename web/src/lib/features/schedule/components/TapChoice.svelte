<script lang="ts">
	/** One full-width choice answered by tapping: a tick, a title, and a short note at the end. */
	let { title, note, chosen, disabled = false, onclick }: { title: string; note?: string; chosen: boolean; disabled?: boolean; onclick: () => void } = $props();
</script>

<button type="button" aria-pressed={chosen} {disabled} {onclick} class="flex min-h-12 w-full items-center gap-3 rounded-lg border px-3 py-2 text-left {chosen ? 'border-brand bg-brand text-brand-on' : 'border-brand-line bg-white text-slate-600'}">
	<i class="ti {chosen ? 'ti-square-check' : 'ti-square'} shrink-0 text-xl" aria-hidden="true"></i>
	<span class="flex min-w-0 flex-1 flex-wrap items-center justify-between gap-x-3 text-sm">
		<span class="font-semibold wrap-break-word">{title}</span>
		{#if note}<span>{note}</span>{/if}
	</span>
</button>
