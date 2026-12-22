<script lang="ts">
	import type { Snippet } from 'svelte';
	import { controlText } from '$lib/text/controls';
	import MenuButton from './MenuButton.svelte';
	import { createButtonRow } from './button-row.svelte';

	/** Every row of buttons: one line on a phone, filled edge to edge, and as wide as its buttons from a tablet up. From three buttons a phone shows the main one wide, the familiar ones as icons, and the rest in the menu. */
	let { class: className = '', children }: { class?: string; children: Snippet } = $props();

	const row = createButtonRow();

	const FILL = 'max-tablet:w-full max-tablet:[&>.btn]:min-w-max! max-tablet:[&>.btn:not(:only-child)]:flex-1';
	/** Tiga tombol atau lebih memakai huruf dan jarak yang lebih kecil. */
	const TIGHT = 'max-tablet:has-[>:nth-child(3)]:gap-1.5 max-tablet:[&:has(>:nth-child(3))>.btn]:px-1.5! max-tablet:[&:has(>:nth-child(3))>.btn]:gap-1! max-tablet:[&:has(>:nth-child(3))>.btn]:text-xs!';
	/** Panah menu tidak ditampilkan di HP, dan mulai empat tombol ikonnya juga, supaya tulisannya tetap utuh. */
	const TEXT_ONLY = 'max-tablet:[&_[data-caret]]:hidden max-tablet:has-[>:nth-child(4)]:gap-1 max-tablet:[&:has(>:nth-child(4))>.btn]:px-1! max-tablet:[&:has(>:nth-child(4))>.btn>i]:hidden';
	/** HP di bawah 360 px: ruang tersisa hanya cukup untuk tulisannya. */
	const NARROW = 'max-hp-sedang:has-[>:nth-child(3)]:gap-1 max-hp-sedang:[&>.btn]:px-1.5! max-hp-sedang:[&>.btn]:text-xs! max-hp-sedang:[&:has(>:nth-child(3))>.btn]:px-1! max-hp-sedang:[&:has(>:nth-child(4))>.btn]:px-0.5! max-hp-sedang:[&:has(>:nth-child(3))>.btn>i]:hidden';
	/** Tablet kecil: empat tombol tetap sebaris dengan jarak yang lebih rapat. */
	const SMALL_TABLET = 'tablet:max-laptop:[&:has(>:nth-child(4))>.btn]:px-2! tablet:max-laptop:[&:has(>:nth-child(4))_[data-caret]]:hidden';
	/** Baris yang dilipat: tombol utama di depan dan lebar, tombol berikon umum menjadi persegi 44 px. */
	const FOLDED = 'max-tablet:w-full max-tablet:[&>.btn]:min-w-max! max-tablet:[&>.btn:not([data-iconic])]:flex-1 max-tablet:[&>[data-primary]]:-order-1 max-tablet:[&>[data-tucked]]:hidden max-tablet:[&>[data-iconic]]:min-w-11! max-tablet:[&>[data-iconic]>[data-label]]:hidden max-tablet:[&>[data-iconic]>[data-caret]]:hidden max-tablet:[&>[data-iconic]>i]:text-lg max-hp-sedang:[&_[data-caret]]:hidden';
</script>

<div class="flex items-center gap-2 empty:hidden tablet:flex-wrap {row.folded ? FOLDED : `${FILL} ${TIGHT} ${TEXT_ONLY} ${NARROW}`} {SMALL_TABLET} {className}">{@render children()}{#if row.tucked.length > 0 && !row.hasMenu}<MenuButton label={controlText.otherActions} icon="dots" items={[]} iconic />{/if}</div>
