<script lang="ts">
	import { dynamicStyle } from '$lib/motion/actions';
	import { formatClockRange } from '$lib/format/datetime';
	import { termText } from '$lib/text/terms';
	import { scheduleText } from '$lib/text/schedule';

	type Code = { code: string; color: string | null; start_clock: string | null; end_clock: string | null; is_day_off?: boolean };

	let { code, showTime = false, dense = false }: { code: Code | undefined; showTime?: boolean; /** Without the dot, for a narrow day cell. */ dense?: boolean } = $props();

	const hours = $derived(code?.is_day_off ? termText.dayOff : formatClockRange(code?.start_clock, code?.end_clock));
</script>

{#if code}
	<span class="inline-flex max-w-full flex-wrap items-center gap-x-1.5 gap-y-0.5">
		<span
			class="inline-flex items-center gap-1.5 max-w-full rounded-lg border py-0.5 text-xs {dense ? 'px-1' : 'px-2'} font-semibold text-slate-800 {code.color ? '' : 'border-slate-200 bg-slate-50'}"
			use:dynamicStyle={{ 'background-color': code.color ? `color-mix(in oklab, ${code.color} 22%, white)` : undefined, 'border-color': code.color }}
			title={hours || undefined}
		>
			{#if !dense}<span class="size-2.5 shrink-0 rounded-full bg-slate-300" use:dynamicStyle={{ 'background-color': code.color }}></span>{/if}<span class="truncate">{code.code}</span>
		</span>
		{#if showTime && hours}<span class="text-xs text-slate-500">{hours}</span>{/if}
	</span>
{:else}
	<span class="text-xs text-slate-500">{scheduleText.noCode}</span>
{/if}
