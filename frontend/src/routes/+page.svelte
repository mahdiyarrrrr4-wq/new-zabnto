<script lang="ts">
	import { auth } from '$lib/auth.svelte';
	import { getStats, getWallet, type Stats, type Wallet } from '$lib/api';
	import { fa, toman, dateFa } from '$lib/format';

	let { data } = $props();
	let stats = $state<Stats | null>(null);
	let wallet = $state<Wallet | null>(null);

	$effect(() => {
		if (auth.signedIn) {
			getStats().then((s) => (stats = s)).catch(() => {});
			getWallet().then((w) => (wallet = w)).catch(() => {});
		}
	});
</script>

<svelte:head>
	<title>زبان تو | انتخاب زبان</title>
</svelte:head>

{#if auth.signedIn && stats}
	<section class="mb-8 grid gap-3 sm:grid-cols-4">
		<div class="rounded-2xl border border-white/10 bg-white/5 p-4">
			<p class="text-sm text-mut">روزهای پشت‌سرهم</p>
			<p class="text-2xl font-black">{fa(stats.streak)}</p>
		</div>
		<div class="rounded-2xl border border-white/10 bg-white/5 p-4">
			<p class="text-sm text-mut">امتیاز امروز</p>
			<p class="text-2xl font-black">{fa(stats.today_points)}</p>
		</div>
		<div class="rounded-2xl border border-white/10 bg-white/5 p-4">
			<p class="text-sm text-mut">درس‌های تمام‌شده</p>
			<p class="text-2xl font-black">{fa(stats.lessons_done)}</p>
		</div>
		<div class="rounded-2xl border border-white/10 bg-white/5 p-4">
			<p class="text-sm text-mut">اشتراک</p>
			{#if wallet?.subscription.active}
				<p class="font-black">فعال تا {dateFa(wallet.subscription.until)}</p>
			{:else}
				<a href="/wallet" class="font-black text-sun">خرید اشتراک</a>
			{/if}
		</div>
	</section>
{/if}

<section class="mb-8">
	<h1 class="text-3xl font-black">چه زبانی یاد بگیریم؟</h1>
	<p class="mt-2 text-mut">هفت زبان، با توضیح فارسی. درس‌ها از A1 تا C2.</p>
</section>

<ul class="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4">
	{#each data.languages as lang (lang.code)}
		<li>
			<a href="/{lang.code}" class="block rounded-2xl border border-white/10 bg-white/5 p-5 transition hover:-translate-y-0.5 hover:bg-white/10">
				<span class="block text-center text-lg font-black">{lang.name}</span>
				<span class="mt-1 block text-center text-xs text-mut">{lang.word_count ? `${fa(lang.word_count)} واژه` : ''}</span>
			</a>
		</li>
	{/each}
</ul>
