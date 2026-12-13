<script lang="ts">
	import { WEB_RELEASE } from '../release';
	import { releaseText } from '$lib/text/release';

	// Bagian tanpa isi tidak tampil.
	const sections = [
		{ title: releaseText.updated, notes: WEB_RELEASE.notes },
		{ title: releaseText.fixed, notes: WEB_RELEASE.fixes },
		{ title: releaseText.removed, notes: WEB_RELEASE.removals }
	].filter((section) => section.notes.length > 0);
</script>

<div class="flex flex-col gap-5">
	{#each sections as section (section.title)}
		<section class="flex flex-col gap-2">
			<h3 class="text-sm font-semibold text-brand-ink">{section.title}</h3>
			<ul class="flex flex-col divide-y divide-slate-100">
				{#each section.notes as note (note.text)}
					<li class="flex items-center gap-3 py-3 first:pt-0 last:pb-0">
						<span class="flex size-9 shrink-0 items-center justify-center rounded-lg bg-brand-soft text-brand">
							<i class="ti ti-{note.icon} text-xl" aria-hidden="true"></i>
						</span>
						<span class="text-sm text-slate-800">{note.text}</span>
					</li>
				{/each}
			</ul>
		</section>
	{/each}
</div>
