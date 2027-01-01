<script lang="ts">
	import { auth } from '$lib/auth.svelte';
	import {
		adminAdjust,
		adminCardRequests,
		adminCodes,
		adminDecide,
		adminMakeCodes,
		adminOverview,
		adminPurchases,
		adminUsers
	} from '$lib/api';
	import { dateFa, errorText, fa, toman } from '$lib/format';

	type Tab = 'overview' | 'sales' | 'members' | 'codes' | 'cards';
	let tab = $state<Tab>('overview');
	let message = $state('');
	let busy = $state(false);

	let overview = $state<Awaited<ReturnType<typeof adminOverview>> | null>(null);
	let purchases = $state<Awaited<ReturnType<typeof adminPurchases>>>([]);
	let members = $state<Awaited<ReturnType<typeof adminUsers>>>([]);
	let codes = $state<Awaited<ReturnType<typeof adminCodes>>>([]);
	let cards = $state<Awaited<ReturnType<typeof adminCardRequests>>>([]);

	let query = $state('');
	let adjustUser = $state('');
	let adjustAmount = $state(0);
	let adjustReason = $state('');
	let codeAmount = $state(100_000);
	let codeCount = $state(1);
	let codeNote = $state('');
	let newCodes = $state<string[]>([]);

	const isAdmin = $derived(auth.isAdmin);

	async function load(t: Tab) {
		tab = t;
		message = '';
		try {
			if (t === 'overview') overview = await adminOverview();
			if (t === 'sales') purchases = await adminPurchases();
			if (t === 'members') members = await adminUsers(query);
			if (t === 'codes') codes = await adminCodes();
			if (t === 'cards') cards = await adminCardRequests();
		} catch (e) {
			message = errorText(e);
		}
	}

	$effect(() => {
		if (isAdmin) load('overview');
	});

	async function run(fn: () => Promise<void>) {
		busy = true;
		message = '';
		try {
			await fn();
		} catch (e) {
			message = errorText(e);
		} finally {
			busy = false;
		}
	}

	const adjust = () =>
		run(async () => {
			const r = await adminAdjust(adjustUser.trim(), Number(adjustAmount), adjustReason || 'شارژ توسط مدیر');
			message = `موجودی ${r.user}: ${toman(r.balance)}`;
			adjustAmount = 0;
			members = await adminUsers(query);
		});

	const makeCodes = () =>
		run(async () => {
			const r = await adminMakeCodes(Number(codeAmount), Number(codeCount), codeNote);
			newCodes = r.codes;
			codes = await adminCodes();
		});

	const decide = (id: string, approve: boolean) =>
		run(async () => {
			await adminDecide(id, approve);
			cards = await adminCardRequests();
		});

	const tabs: [Tab, string][] = [
		['overview', 'خلاصه'],
		['sales', 'فروش'],
		['members', 'اعضا'],
		['codes', 'کدهای شارژ'],
		['cards', 'پرداخت کارتی']
	];
</script>

<svelte:head>
	<title>زبان تو | مدیریت</title>
</svelte:head>

<h1 class="text-3xl font-black">مدیریت</h1>

{#if !auth.signedIn}
	<p class="mt-6"><a href="/login" class="text-sun">وارد شو</a> تا ادامه دهی.</p>
{:else if !isAdmin}
	<p class="mt-6 text-red-300">این بخش فقط برای مدیران است.</p>
{:else}
	<nav class="mt-6 flex flex-wrap gap-2">
		{#each tabs as [key, label] (key)}
			<button onclick={() => load(key)} class="rounded-full border px-4 py-1.5 text-sm font-bold {tab === key ? 'border-sun bg-sun text-night' : 'border-white/20'}">{label}</button>
		{/each}
	</nav>

	{#if message}<p role="status" class="mt-4 text-sun">{message}</p>{/if}

	{#if tab === 'overview' && overview}
		<section class="mt-6 grid gap-4 sm:grid-cols-5">
			<div class="rounded-2xl border border-white/10 bg-white/5 p-4"><p class="text-sm text-mut">اعضا</p><p class="text-2xl font-black">{fa(overview.members)}</p></div>
			<div class="rounded-2xl border border-white/10 bg-white/5 p-4"><p class="text-sm text-mut">فروش</p><p class="text-2xl font-black">{fa(overview.purchases)}</p></div>
			<div class="rounded-2xl border border-white/10 bg-white/5 p-4"><p class="text-sm text-mut">درآمد</p><p class="text-xl font-black">{toman(overview.revenue)}</p></div>
			<div class="rounded-2xl border border-white/10 bg-white/5 p-4"><p class="text-sm text-mut">کارت در انتظار</p><p class="text-2xl font-black">{fa(overview.pending_card_requests)}</p></div>
			<div class="rounded-2xl border border-white/10 bg-white/5 p-4"><p class="text-sm text-mut">کد شارژ آزاد</p><p class="text-2xl font-black">{fa(overview.unused_codes)}</p></div>
		</section>
	{/if}

	{#if tab === 'sales'}
		<table class="mt-6 w-full text-sm">
			<thead class="text-mut"><tr><th class="py-2 text-start">تاریخ</th><th class="text-start">خریدار</th><th class="text-start">پلن</th><th class="text-start">روش</th><th class="text-start">مبلغ</th></tr></thead>
			<tbody class="divide-y divide-white/10">
				{#each purchases as p (p.id)}
					<tr><td class="py-2">{dateFa(p.created)}</td><td>{p.buyer}</td><td>{p.plan === 'm' ? 'ماهانه' : 'سالانه'}</td><td>{p.via}</td><td>{toman(p.amount)}</td></tr>
				{:else}
					<tr><td colspan="5" class="py-4 text-mut">هنوز فروشی ثبت نشده است.</td></tr>
				{/each}
			</tbody>
		</table>
	{/if}

	{#if tab === 'members'}
		<section class="mt-6 grid gap-6 md:grid-cols-2">
			<div>
				<div class="flex gap-2">
					<input bind:value={query} placeholder="جستجو: نام، ایمیل، شماره یا کد دعوت" class="flex-1 rounded-lg bg-night/60 px-3 py-2" />
					<button onclick={() => load('members')} class="rounded-xl bg-white/10 px-4 font-bold">جستجو</button>
				</div>
				<ul class="mt-4 divide-y divide-white/10 rounded-xl border border-white/10">
					{#each members as m (m.id)}
						<li class="px-4 py-2 text-sm">
							<span class="font-bold">{m.name || '—'}</span> <span class="text-mut" dir="ltr">{m.email}</span>
							<span class="float-end">{toman(m.balance)}{m.role === 'admin' ? ' · مدیر' : ''}</span>
						</li>
					{/each}
				</ul>
			</div>
			<form onsubmit={(e) => { e.preventDefault(); adjust(); }} class="grid h-fit gap-3 rounded-2xl border border-white/10 bg-white/5 p-5">
				<h2 class="font-black">تغییر موجودی</h2>
				<input bind:value={adjustUser} required placeholder="ایمیل، شماره یا کد دعوت" dir="ltr" class="rounded-lg bg-night/60 px-3 py-2" />
				<input type="number" bind:value={adjustAmount} required dir="ltr" class="rounded-lg bg-night/60 px-3 py-2" placeholder="مبلغ (منفی برای کاهش)" />
				<input bind:value={adjustReason} placeholder="دلیل" class="rounded-lg bg-night/60 px-3 py-2" />
				<button disabled={busy} class="rounded-xl bg-sun py-2 font-black text-night disabled:opacity-60">ثبت</button>
			</form>
		</section>
	{/if}

	{#if tab === 'codes'}
		<section class="mt-6 grid gap-6 md:grid-cols-2">
			<form onsubmit={(e) => { e.preventDefault(); makeCodes(); }} class="grid gap-3 rounded-2xl border border-white/10 bg-white/5 p-5">
				<h2 class="font-black">ساخت کد شارژ</h2>
				<input type="number" bind:value={codeAmount} min="1000" step="1000" dir="ltr" class="rounded-lg bg-night/60 px-3 py-2" />
				<input type="number" bind:value={codeCount} min="1" max="50" dir="ltr" class="rounded-lg bg-night/60 px-3 py-2" />
				<input bind:value={codeNote} placeholder="یادداشت" class="rounded-lg bg-night/60 px-3 py-2" />
				<button disabled={busy} class="rounded-xl bg-sun py-2 font-black text-night disabled:opacity-60">ساخت</button>
				{#if newCodes.length}
					<div class="rounded-lg bg-night/60 p-3 font-mono text-sm" dir="ltr">{newCodes.join('  ')}</div>
				{/if}
			</form>
			<ul class="divide-y divide-white/10 rounded-xl border border-white/10 text-sm">
				{#each codes as c (c.code)}
					<li class="flex items-center gap-3 px-4 py-2">
						<span class="font-mono" dir="ltr">{c.code}</span>
						<span class="flex-1 text-mut">{c.note}</span>
						<span>{toman(c.amount)}</span>
						<span class={c.used_at ? 'text-mut' : 'text-emerald-300'}>{c.used_at ? 'استفاده شده' : 'آزاد'}</span>
					</li>
				{/each}
			</ul>
		</section>
	{/if}

	{#if tab === 'cards'}
		<ul class="mt-6 divide-y divide-white/10 rounded-xl border border-white/10">
			{#each cards as r (r.id)}
				<li class="flex flex-wrap items-center gap-3 px-4 py-3 text-sm">
					<span class="flex-1">{r.buyer} · {r.plan === 'm' ? 'ماهانه' : 'سالانه'} · {toman(r.amount)}</span>
					<span class="text-mut">{r.status === 'pending' ? 'در انتظار' : r.status === 'approved' ? 'تأیید شد' : 'رد شد'}</span>
					{#if r.status === 'pending'}
						<button disabled={busy} onclick={() => decide(r.id, true)} class="rounded-lg bg-emerald-400/20 px-3 py-1 font-bold">تأیید</button>
						<button disabled={busy} onclick={() => decide(r.id, false)} class="rounded-lg bg-red-400/20 px-3 py-1 font-bold">رد</button>
					{/if}
				</li>
			{:else}
				<li class="px-4 py-4 text-mut">درخواستی نیست.</li>
			{/each}
		</ul>
	{/if}
{/if}
