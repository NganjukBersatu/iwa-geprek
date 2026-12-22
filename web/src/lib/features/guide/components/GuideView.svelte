<script lang="ts">
	import ButtonRow from '$lib/components/button/ButtonRow.svelte';
	import { access } from '$lib/auth/access.svelte';
	import Button from '$lib/components/button/Button.svelte';
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import { PAGES } from '$lib/nav/pages';
	import { guideText as text } from '$lib/text/guide';
	import { tour } from '../tour.svelte';

	// Hanya langkah pada halaman yang boleh dibuka akun ini.
	const stages = $derived(
		text.stages.map((stage) => ({ ...stage, items: stage.items.filter((item) => access.opens(PAGES[item.page].screen)) })).filter((stage) => stage.items.length > 0)
	);
</script>

<div class="flex flex-col gap-6">
	{#each stages as stage (stage.title)}
		<Card>
			<CardHeader title={stage.title} description={stage.description}>
				{#snippet actions()}
					<Button label={text.startStage} icon="player-play" variant="primary" onclick={() => tour.start(stage)} />
				{/snippet}
			</CardHeader>
			<ul class="mt-2 flex flex-col divide-y divide-brand-line">
				{#each stage.items as item, at (item.title)}
					<li class="flex flex-col gap-2 py-3 tablet:flex-row tablet:items-center tablet:justify-between">
						<div class="min-w-0">
							<p class="font-semibold text-brand-ink">{item.title}</p>
							<p class="text-sm text-brand-muted">{item.body}</p>
						</div>
						<ButtonRow class="tablet:shrink-0">
							<Button label={text.show} small onclick={() => tour.start(stage, at)} />
							<Button label={text.open} variant="tertiary" small href={PAGES[item.page].path} />
						</ButtonRow>
					</li>
				{/each}
			</ul>
		</Card>
	{/each}
</div>
