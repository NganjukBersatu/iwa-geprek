export type DragItem = { kind: 'pool'; userId: string; label: string } | { kind: 'assignment'; id: string; label: string };
export type DropTarget = { kind: 'date'; date: string } | { kind: 'assignment'; id: string; date: string | null } | { kind: 'pool' };

const MOVE_THRESHOLD = 6;
const HOLD_MILLISECONDS = 400;
const EDGE_PIXELS = 72;
const SCROLL_STEP = 14;

/**
 * Drag with pointer events: a mouse drags at once, a finger has to hold first, so scrolling the board never moves a schedule.
 * Drop targets mark themselves with data-drop="date|assignment|pool" and the matching data-date or data-id.
 */
export class Drag {
	item = $state<DragItem | null>(null);
	x = $state(0);
	y = $state(0);
	over = $state<DropTarget | null>(null);

	/** True when the latest press is answered here (a mouse, or a finger that dragged), so the element ignores its click. */
	handled = false;
	private touch = false;
	private hold: ReturnType<typeof setTimeout> | undefined;
	private pending: DragItem | null = null;
	private frame = 0;
	private startX = 0;
	private startY = 0;

	constructor(
		private readonly ondrop: (item: DragItem, target: DropTarget) => void,
		private readonly onclick: (item: DragItem) => void
	) {}

	start = (event: PointerEvent, item: DragItem): void => {
		this.touch = event.pointerType !== 'mouse';
		this.handled = !this.touch;
		if (event.button !== 0 || !event.isPrimary) return;
		this.pending = item;
		this.startX = event.clientX;
		this.startY = event.clientY;
		if (this.touch) {
			this.hold = setTimeout(this.pick, HOLD_MILLISECONDS);
			window.addEventListener('touchmove', this.keepStill, { passive: false });
			window.addEventListener('contextmenu', this.block);
		}
		window.addEventListener('pointermove', this.move);
		window.addEventListener('pointerup', this.end);
		window.addEventListener('pointercancel', this.cancel);
	};

	private pick = (): void => {
		this.item = this.pending;
		this.handled = true;
		this.x = this.startX;
		this.y = this.startY;
		this.frame = requestAnimationFrame(this.scroll);
	};

	/** Once a finger holds a card the page must not scroll with it; before that it scrolls as usual. */
	private keepStill = (event: TouchEvent): void => {
		if (this.item) event.preventDefault();
	};

	private block = (event: Event): void => event.preventDefault();

	private target(x: number, y: number): DropTarget | null {
		const element = document.elementFromPoint(x, y)?.closest<HTMLElement>('[data-drop]');
		if (!element) return null;
		const { drop, date, id } = element.dataset;
		if (drop === 'date' && date) return { kind: 'date', date };
		if (drop === 'assignment' && id) return { kind: 'assignment', id, date: element.closest<HTMLElement>('[data-drop="date"]')?.dataset.date ?? null };
		if (drop === 'pool') return { kind: 'pool' };
		return null;
	}

	private move = (event: PointerEvent): void => {
		if (!this.pending) return;
		if (!this.item) {
			if (Math.hypot(event.clientX - this.startX, event.clientY - this.startY) < MOVE_THRESHOLD) return;
			if (this.touch) return this.cancel();
			this.pick();
		}
		this.x = event.clientX;
		this.y = event.clientY;
		this.over = this.target(event.clientX, event.clientY);
	};

	/** Di dekat tepi papan dan halaman, keduanya ikut bergulir mengikuti jari, supaya kotak di luar layar tetap terjangkau. */
	private scroll = (): void => {
		const board = document.querySelector<HTMLElement>('[data-drag-scroll]');
		const page = document.querySelector<HTMLElement>('[data-page-scroll]');
		if (this.item) {
			if (board) {
				const box = board.getBoundingClientRect();
				if (this.x > box.right - EDGE_PIXELS) {
					board.scrollLeft += SCROLL_STEP;
				} else if (this.x < box.left + EDGE_PIXELS) {
					board.scrollLeft -= SCROLL_STEP;
				}
			}
			if (page) {
				const box = page.getBoundingClientRect();
				if (this.y > box.bottom - EDGE_PIXELS) {
					page.scrollTop += SCROLL_STEP;
				} else if (this.y < box.top + EDGE_PIXELS) {
					page.scrollTop -= SCROLL_STEP;
				}
			}
			this.over = this.target(this.x, this.y);
		}
		this.frame = requestAnimationFrame(this.scroll);
	};

	private end = (event: PointerEvent): void => {
		const pending = this.pending;
		const dragging = this.item;
		const target = dragging ? this.target(event.clientX, event.clientY) : null;
		this.cancel();
		if (!pending) return;
		if (dragging) {
			if (target) this.ondrop(dragging, target);
		} else if (!this.touch) {
			this.onclick(pending);
		}
	};

	private cancel = (): void => {
		clearTimeout(this.hold);
		cancelAnimationFrame(this.frame);
		window.removeEventListener('touchmove', this.keepStill);
		window.removeEventListener('contextmenu', this.block);
		window.removeEventListener('pointermove', this.move);
		window.removeEventListener('pointerup', this.end);
		window.removeEventListener('pointercancel', this.cancel);
		this.pending = null;
		this.item = null;
		this.over = null;
	};
}
