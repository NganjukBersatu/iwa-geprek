<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { untrack } from 'svelte';
	import Button from '$lib/components/button/Button.svelte';
	import { dynamicStyle } from '$lib/motion/actions';
	import { ingredientNewPath, lossNewPath, PAGES, receiptNewPath } from '$lib/nav/pages';
	import { TRIAL, WASTE } from '$lib/features/ingredient-losses/kinds';
	import { format } from '$lib/text/format';
	import { guideText as text } from '$lib/text/guide';
	import { tour } from '../tour.svelte';

	const RING_PADDING = 6;
	const CARD_WIDTH = 320;
	const GAP = 16;
	const EDGE = 12;
	const FORMS = {
		ingredient: () => ingredientNewPath(),
		indirectIngredient: () => ingredientNewPath(true),
		receipt: receiptNewPath,
		damaged: () => lossNewPath(WASTE),
		rnd: () => lossNewPath(TRIAL)
	};

	let rect = $state.raw<DOMRect | null>(null);
	let target: HTMLElement | null = null;
	// Setelah sasaran ditekan, sorotan disingkirkan supaya formulir atau dialog yang terbuka bisa diisi.
	let engaged = $state(false);
	// Selama halaman membuka dialognya sendiri, tur menyingkir penuh.
	let blocked = $state(false);
	let cardHeight = $state(0);

	const step = $derived(tour.step);
	const last = $derived(tour.index === (tour.stage?.items.length ?? 0) - 1);
	const spot = $derived(engaged ? null : rect);

	function find(wanted: string | undefined, selector?: string, field?: string): HTMLElement | null {
		const main = document.querySelector('main');
		if (!main) return null;
		if (field) {
			const label = [...main.querySelectorAll<HTMLElement>('label')].find((element) => element.offsetParent !== null && (element.textContent ?? '').trim().startsWith(field));
			// Label yang membungkus kotak centangnya sendiri disorot utuh; label lain disorot bersama isiannya.
			return label?.querySelector('input') ? label : (label?.parentElement ?? null);
		}
		if (selector) {
			const marked = [...main.querySelectorAll<HTMLElement>(selector)].find((element) => element.offsetParent !== null);
			const actions = marked?.querySelectorAll<HTMLElement>('button, a[href]');
			return actions?.length === 1 ? (actions[0] ?? null) : (marked ?? null);
		}
		const candidates = [...main.querySelectorAll<HTMLElement>(wanted ? 'button, a[href], [role=tab]' : 'h1')];
		return candidates.find((element) => element.offsetParent !== null && (!wanted || (element.textContent ?? '').trim().startsWith(wanted))) ?? null;
	}

	function locate(): void {
		blocked = document.querySelector('[data-scope="dialog"][data-part="content"]') !== null;
		const found = find(step?.target, step?.selector, step?.field);
		if (found && found !== target) found.scrollIntoView({ block: 'center', behavior: 'instant' });
		target = found;
		rect = found?.getBoundingClientRect() ?? null;
	}

	// Alamat dibaca tanpa dilacak: berpindah halaman sendiri tidak boleh ditarik kembali.
	$effect(() => {
		if (!step) return;
		const path = step.form ? FORMS[step.form]() : PAGES[step.page].path;
		engaged = false;
		target = null;
		rect = null;
		// Alamat isian bisa membawa query (bahan tidak langsung, jenis catatan), jadi query ikut dibandingkan.
		if (untrack(() => page.url.pathname + page.url.search) !== path) void goto(path).then(locate);
		else untrack(locate);

		// Halaman memuat datanya belakangan, jadi sasaran dicari ulang setiap isi halaman berubah.
		const observer = new MutationObserver(locate);
		observer.observe(document.body, { childList: true, subtree: true });
		const pressed = (event: MouseEvent): void => {
			if (!(event.target instanceof Element) || !target?.contains(event.target)) return;
			engaged = true;
			// Ditunda supaya aksi tombolnya berjalan lebih dulu, baru tur maju.
			if (step.advance && event.target.closest('button, a[href]')) setTimeout(() => tour.next());
		};
		const keys = (event: KeyboardEvent): void => {
			if (event.key === 'Escape' && !blocked) tour.stop();
		};
		window.addEventListener('resize', locate);
		window.addEventListener('scroll', locate, true);
		window.addEventListener('click', pressed, true);
		window.addEventListener('keydown', keys);
		return () => {
			observer.disconnect();
			window.removeEventListener('resize', locate);
			window.removeEventListener('scroll', locate, true);
			window.removeEventListener('click', pressed, true);
			window.removeEventListener('keydown', keys);
		};
	});

	const px = (value: number): string => `${value}px`;

	const hole = $derived.by(() => {
		if (!spot) return {};
		const left = px(Math.max(spot.left - RING_PADDING, 0));
		const top = px(Math.max(spot.top - RING_PADDING, 0));
		const right = px(spot.right + RING_PADDING);
		const bottom = px(spot.bottom + RING_PADDING);
		return { 'clip-path': `polygon(evenodd,0 0,100% 0,100% 100%,0 100%,0 0,${left} ${top},${left} ${bottom},${right} ${bottom},${right} ${top},${left} ${top})` };
	});

	// Di kanan sasaran bila muat, selain itu di bawah atau di atasnya.
	const place = $derived.by(() => {
		if (!spot) return {};
		const beside = spot.right + GAP + CARD_WIDTH + EDGE <= window.innerWidth;
		const left = beside ? spot.right + GAP : Math.max(Math.min(spot.left, window.innerWidth - CARD_WIDTH - EDGE), EDGE);
		const below = beside ? spot.top : spot.bottom + GAP;
		const top = below + cardHeight + EDGE > window.innerHeight ? spot.top - cardHeight - GAP : below;
		return { left: px(left), top: px(Math.max(top, EDGE)) };
	});
</script>

{#if tour.stage && step && !blocked}
	{#if spot}
		<div class="pointer-events-none fixed inset-0 z-60 bg-black/25 backdrop-blur-xs" use:dynamicStyle={hole} aria-hidden="true"></div>
		<div
			class="pointer-events-none fixed z-61 rounded-lg border-4 border-warning-500"
			use:dynamicStyle={{ left: px(spot.left - RING_PADDING), top: px(spot.top - RING_PADDING), width: px(spot.width + RING_PADDING * 2), height: px(spot.height + RING_PADDING * 2) }}
			aria-hidden="true"
		></div>
	{/if}
	<div
		bind:clientHeight={cardHeight}
		use:dynamicStyle={place}
		role="dialog"
		aria-live="polite"
		aria-label={step.title}
		class="fixed z-62 flex w-80 max-w-[calc(100vw-1.5rem)] flex-col gap-3 rounded-xl border border-brand-line bg-white p-4 shadow-xl {spot ? '' : 'right-3 bottom-3'}"
	>
		<p class="text-xs font-semibold text-brand-muted">{format(text.counter, { stage: tour.stage.title, current: String(tour.index + 1), total: String(tour.stage.items.length) })}</p>
		<p class="font-semibold text-brand-ink">{step.title}</p>
		<p class="text-sm text-brand-muted">{step.body}</p>
		<div class="flex items-center justify-between gap-2">
			<Button label={text.close} variant="tertiary" small onclick={() => tour.stop()} />
			<div class="flex gap-2">
				{#if tour.index > 0}<Button label={text.previous} small onclick={() => tour.previous()} />{/if}
				<Button label={last ? text.finish : text.next} variant="primary" small onclick={() => tour.next()} />
			</div>
		</div>
	</div>
{/if}
