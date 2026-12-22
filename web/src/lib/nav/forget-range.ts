import { beforeNavigate } from '$app/navigation';
import { memoryKey, remember } from '$lib/stores/memory';

/** The range is remembered only inside this part of the site, so it opens on its usual dates the next time. */
export function forgetRangeOutside(path: string, filter: string): void {
	beforeNavigate(({ to }) => {
		if (!to?.url.pathname.startsWith(path)) remember(memoryKey.filter(filter), null);
	});
}
