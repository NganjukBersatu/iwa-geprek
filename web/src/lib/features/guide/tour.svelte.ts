import type { GuideStage } from '$lib/text/guide';

/** Satu tur hanya menjalani satu bagian panduan. */
class Tour {
	stage = $state.raw<GuideStage | null>(null);
	index = $state(0);
	readonly step = $derived(this.stage?.items[this.index]);

	start(stage: GuideStage, at = 0): void {
		this.stage = stage;
		this.index = at;
	}

	next(): void {
		if (this.stage && this.index < this.stage.items.length - 1) this.index += 1;
		else this.stop();
	}

	previous(): void {
		this.index = Math.max(this.index - 1, 0);
	}

	stop(): void {
		this.stage = null;
		this.index = 0;
	}
}

export const tour = new Tour();
