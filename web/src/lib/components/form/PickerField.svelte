<script lang="ts">
	import type { Snippet } from 'svelte';
	import FieldLabel from './FieldLabel.svelte';
	import FieldMessage from './FieldMessage.svelte';

	/** A form field that opens a panel to choose from, for choices too many or too rich for a plain dropdown. */
	let {
		label,
		summary,
		chosen,
		open = $bindable(false),
		hint,
		error,
		required = false,
		children
	}: {
		label: string;
		/** What the closed field shows: the current choice, or what to do when there is none. */
		summary: string;
		/** False greys the summary, which then reads as a prompt. */
		chosen: boolean;
		open?: boolean;
		hint?: string;
		/** Replaces the hint and marks the box; the message says what is wrong and how to fix it. */
		error?: string;
		required?: boolean;
		children: Snippet;
	} = $props();

	const id = $props.id();
	const messageId = `${id}-message`;
	let trigger = $state<HTMLButtonElement>();

	// Esc closes the open panel and returns to the field, without also closing the dialog around it.
	function keydown(event: KeyboardEvent): void {
		if (event.key !== 'Escape' || !open) return;
		event.preventDefault();
		event.stopPropagation();
		open = false;
		trigger?.focus();
	}
</script>

<div class="flex flex-col gap-1" role="presentation" onkeydown={keydown}>
	<FieldLabel for={id} {label} {required} />
	<button
		{id}
		bind:this={trigger}
		type="button"
		aria-expanded={open}
		aria-describedby={error || hint ? messageId : undefined}
		data-invalid={error ? true : undefined}
		onclick={() => (open = !open)}
		class="flex min-h-10 w-full items-center justify-between gap-2 rounded-md border bg-white px-3 py-2 text-left text-sm text-slate-800 focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand-line {error ? 'border-danger-500' : 'border-slate-200'}"
	>
		<span class="truncate {chosen ? '' : 'text-slate-500'}">{summary}</span>
		<i class="ti {open ? 'ti-chevron-up' : 'ti-chevron-down'} text-slate-400" aria-hidden="true"></i>
	</button>
	{#if open}
		<div class="flex flex-col gap-2 rounded-md border border-slate-200 bg-slate-50 p-2">{@render children()}</div>
	{/if}
	<FieldMessage id={messageId} {error} {hint} />
</div>
