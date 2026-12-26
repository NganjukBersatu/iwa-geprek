<script lang="ts">
	import { page } from '$app/state';
	import { onMount } from 'svelte';
	import LoginView from '$lib/features/login/components/LoginView.svelte';
	import { LoginState } from '$lib/features/login/login.svelte';
	import { authText } from '$lib/text/auth';

	const login = new LoginState(page.url.searchParams.get('dari'));

	onMount(() => void login.resume());
</script>

<svelte:head><title>{authText.login.pageTitle}</title></svelte:head>

<LoginView {login} />
