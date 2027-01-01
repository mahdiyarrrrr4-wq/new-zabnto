<script lang="ts">
	import '../app.css';
	import { auth } from '$lib/auth.svelte';
	import { goto } from '$app/navigation';

	let { children } = $props();

	function logout() {
		auth.logout();
		goto('/');
	}
</script>

<header class="sticky top-0 z-10 border-b border-white/10 bg-night/70 backdrop-blur">
	<nav class="mx-auto flex max-w-5xl items-center gap-4 px-5 py-4">
		<a href="/" class="text-lg font-black">زبان تو</a>
		<div class="flex-1"></div>
		{#if auth.signedIn}
			<span class="text-sm text-mut">{auth.user?.name || auth.user?.email}</span>
			<button onclick={logout} class="rounded-full border border-white/20 px-4 py-1.5 text-sm font-bold hover:bg-white/10">
				خروج
			</button>
		{:else}
			<a href="/login" class="rounded-full bg-sun px-4 py-1.5 text-sm font-black text-night">ورود</a>
		{/if}
	</nav>
</header>

<main class="mx-auto max-w-5xl px-5 py-8">
	{@render children()}
</main>
