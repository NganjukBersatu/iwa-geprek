<script lang="ts">
	import Card from '$lib/components/card/Card.svelte';
	import CardHeader from '$lib/components/card/CardHeader.svelte';
	import PageHeader from '$lib/components/header/PageHeader.svelte';
	import Tabs from '$lib/components/tabs/Tabs.svelte';
	import GuideView from '$lib/features/guide/components/GuideView.svelte';
	import ReleaseSections from '$lib/features/release/components/ReleaseSections.svelte';
	import { WEB_RELEASE } from '$lib/features/release/release';
	import { guideText as text } from '$lib/text/guide';
	import { format } from '$lib/text/format';

	const tabs = [
		{ key: 'new', icon: 'sparkles', label: text.tabNew },
		{ key: 'guide', icon: 'help-circle', label: text.title }
	];
	let tab = $state('new');
</script>

<PageHeader title={text.title} description={text.description} />

<Tabs {tabs} label={text.tabsLabel} variant="pill" class="mt-6" bind:value={tab} />

<div class="mt-6">
	{#if tab === 'new'}
		<Card>
			<CardHeader title={format(text.newVersion, { version: WEB_RELEASE.version })} />
			<div class="mt-4"><ReleaseSections /></div>
		</Card>
	{:else}
		<GuideView />
	{/if}
</div>
