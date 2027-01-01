<script lang="ts">
	import '../app.css';
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { auth } from '$lib/auth.svelte';
	import { getMe } from '$lib/api';

	let { children } = $props();

	// Load the profile (role, plan, referral code) once the user is signed in.
	$effect(() => {
		if (auth.signedIn && !auth.me) {
			getMe()
				.then((me) => auth.setMe(me))
				.catch(() => auth.logout());
		}
	});

	onMount(() => {
		auth.sync();
	});

	function logout() {
		auth.logout();
		goto('/');
	}

	const links = [
		{ href: '/race', label: 'مسابقه' },
		{ href: '/wallet', label: 'کیف پول' }
	];
</script>

<header class="sticky top-0 z-10 border-b border-white/10 bg-night/70 backdrop-blur">
	<nav class="mx-auto flex max-w-5xl flex-wrap items-center gap-3 px-5 py-3">
		<a href="/" class="text-lg font-black">زبان تو</a>
		{#if auth.signedIn}
			{#each links as link (link.href)}
				<a href={link.href} class="rounded-lg px-3 py-1 text-sm font-bold text-mut hover:text-ink {page.url.pathname.startsWith(link.href) ? 'text-ink' : ''}">{link.label}</a>
			{/each}
			{#if auth.isAdmin}
				<a href="/admin" class="rounded-lg px-3 py-1 text-sm font-bold text-sun">مدیریت</a>
			{/if}
		{/if}
		<div class="flex-1"></div>
		{#if auth.signedIn}
			<span class="hidden text-sm text-mut sm:inline">{auth.user?.name || auth.user?.email}</span>
			<button onclick={logout} class="rounded-full border border-white/20 px-4 py-1.5 text-sm font-bold hover:bg-white/10">خروج</button>
		{:else}
			<a href="/login" class="rounded-full bg-sun px-4 py-1.5 text-sm font-black text-night">ورود</a>
		{/if}
	</nav>
</header>

<main class="mx-auto max-w-5xl px-5 py-8">
	{@render children()}
</main>
