<script lang="ts">
	import { auth } from '$lib/auth.svelte';
	import { buyPlan, claimReferral, getWallet, redeemCode, requestCard, sendMoney, spinWheel, type Wallet } from '$lib/api';
	import { dateFa, errorText, fa, toman } from '$lib/format';
	import { page } from '$app/state';

	let wallet = $state<Wallet | null>(null);
	let loadError = $state('');
	let message = $state('');
	let busy = $state(false);

	let code = $state('');
	let plan = $state<'m' | 'y'>('m');
	let coupon = $state('');
	let giftTo = $state('');
	let sendTo = $state('');
	let sendAmount = $state(20_000);
	let friendCode = $state('');
	let spinResult = $state('');

	async function refresh() {
		try {
			wallet = await getWallet();
			loadError = '';
		} catch (e) {
			loadError = errorText(e, 'کیف پول بارگذاری نشد.');
		}
	}

	$effect(() => {
		if (auth.signedIn) refresh();
	});

	async function act(fn: () => Promise<string>) {
		busy = true;
		message = '';
		try {
			message = await fn();
			await refresh();
		} catch (e) {
			message = errorText(e);
		} finally {
			busy = false;
		}
	}

	const redeem = () =>
		act(async () => {
			const r = await redeemCode(code.trim());
			code = '';
			return `${toman(r.added)} به کیف پول اضافه شد.`;
		});

	const buy = () =>
		act(async () => {
			const r = await buyPlan(plan, { coupon: coupon || undefined, to: giftTo.trim() || undefined });
			coupon = '';
			giftTo = '';
			return r.gift_to ? `اشتراک هدیه شد. ${toman(r.paid)} پرداخت شد.` : `اشتراک فعال شد تا ${dateFa(r.until)}. ${toman(r.paid)} پرداخت شد.`;
		});

	const send = () =>
		act(async () => {
			const r = await sendMoney(sendTo.trim(), Number(sendAmount));
			sendTo = '';
			return `${toman(Number(sendAmount))} برای ${r.to} فرستاده شد.`;
		});

	const spin = () =>
		act(async () => {
			const r = await spinWheel();
			spinResult = r.label;
			return r.percent ? `تبریک! ${r.label} برای اشتراک ماهانه (۳۰ روز).` : 'این بار جایزه‌ای نبود.';
		});

	const card = () =>
		act(async () => `درخواست پرداخت کارتی ثبت شد (${toman(wallet?.plans[plan].price ?? 0)}). بعد از تأیید مدیر فعال می‌شود.`);

	const claim = () =>
		act(async () => {
			const r = await claimReferral(friendCode.trim().toUpperCase());
			friendCode = '';
			return `کد دعوت ${r.inviter} ثبت شد.`;
		});

	const inviteLink = $derived(wallet ? `${page.url.origin}/login?ref=${wallet.referral.code}` : '');
</script>

<svelte:head>
	<title>زبان تو | کیف پول</title>
</svelte:head>

<h1 class="text-3xl font-black">کیف پول و اشتراک</h1>

{#if !auth.signedIn}
	<p class="mt-6 rounded-xl bg-white/5 p-4">برای دیدن کیف پول باید وارد شوی.</p>
	<a href="/login" class="mt-3 inline-block rounded-xl bg-sun px-5 py-2 font-black text-night">ورود</a>
{:else if loadError}
	<p role="alert" class="mt-6 text-red-300">{loadError}</p>
{:else if wallet}
	<section class="mt-6 grid gap-4 sm:grid-cols-3">
		<div class="rounded-2xl border border-white/10 bg-white/5 p-5">
			<p class="text-sm text-mut">موجودی</p>
			<p class="text-2xl font-black">{toman(wallet.balance)}</p>
		</div>
		<div class="rounded-2xl border border-white/10 bg-white/5 p-5">
			<p class="text-sm text-mut">اشتراک</p>
			{#if wallet.subscription.active}
				<p class="font-black">فعال تا {dateFa(wallet.subscription.until)}</p>
			{:else}
				<p class="font-black text-mut">فعال نیست</p>
			{/if}
		</div>
		<div class="rounded-2xl border border-white/10 bg-white/5 p-5">
			<p class="text-sm text-mut">دعوت دوستان</p>
			<p class="font-black">{fa(wallet.referral.paid)} دعوت فعال · {fa(wallet.referral.pending)} در انتظار</p>
			<p class="mt-2 break-all font-mono text-sm" dir="ltr">{inviteLink}</p>
		</div>
	</section>

	{#if message}<p role="status" class="mt-4 text-sun">{message}</p>{/if}

	<div class="mt-8 grid gap-6 md:grid-cols-2">
		<section class="rounded-2xl border border-white/10 bg-white/5 p-5">
			<h2 class="mb-3 font-black">خرید اشتراک</h2>
			<div class="grid gap-3">
				<div class="flex gap-2">
					<button onclick={() => (plan = 'm')} class="flex-1 rounded-xl py-2 font-bold {plan === 'm' ? 'bg-sun text-night' : 'bg-white/10'}">ماهانه · {toman(wallet.plans.m.price)}</button>
					<button onclick={() => (plan = 'y')} class="flex-1 rounded-xl py-2 font-bold {plan === 'y' ? 'bg-sun text-night' : 'bg-white/10'}">سالانه · {toman(wallet.plans.y.price)}</button>
				</div>
				{#if plan === 'm' && wallet.coupons.length}
					<select bind:value={coupon} class="rounded-lg bg-night/60 px-3 py-2">
						<option value="">بدون تخفیف</option>
						{#each wallet.coupons as c (c.id)}
							<option value={c.id}>{fa(c.percent)}٪ تخفیف (تا {dateFa(c.expires)})</option>
						{/each}
					</select>
				{/if}
				<input bind:value={giftTo} placeholder="برای هدیه: ایمیل، شماره یا کد دعوت دوست" class="rounded-lg bg-night/60 px-3 py-2" dir="ltr" />
				<button onclick={buy} disabled={busy} class="rounded-xl bg-sun py-2.5 font-black text-night disabled:opacity-60">خرید از کیف پول</button>
				<button onclick={card} disabled={busy} class="rounded-xl border border-white/20 py-2.5 font-bold disabled:opacity-60">پرداخت با کارت (با تأیید مدیر)</button>
			</div>
		</section>

		<section class="rounded-2xl border border-white/10 bg-white/5 p-5">
			<h2 class="mb-3 font-black">شارژ با کد</h2>
			<div class="flex gap-2">
				<input bind:value={code} placeholder="کد شارژ" dir="ltr" class="flex-1 rounded-lg bg-night/60 px-3 py-2 font-mono uppercase" />
				<button onclick={redeem} disabled={busy || code.length < 4} class="rounded-xl bg-white/10 px-4 font-bold disabled:opacity-50">ثبت</button>
			</div>

			<h2 class="mb-3 mt-8 font-black">ارسال هدیهٔ پول</h2>
			<div class="grid gap-2">
				<input bind:value={sendTo} placeholder="ایمیل، شماره یا کد دعوت" dir="ltr" class="rounded-lg bg-night/60 px-3 py-2" />
				<input type="number" min="10000" step="1000" bind:value={sendAmount} class="rounded-lg bg-night/60 px-3 py-2" dir="ltr" />
				<button onclick={send} disabled={busy || !sendTo} class="rounded-xl bg-white/10 py-2 font-bold disabled:opacity-50">ارسال</button>
			</div>
		</section>

		<section class="rounded-2xl border border-white/10 bg-white/5 p-5">
			<h2 class="mb-3 font-black">گردونهٔ هفتگی</h2>
			<p class="text-sm text-mut">
				برای چرخاندن گردونه باید {fa(wallet.spin.need_streak)} روز پشت‌سرهم درس بخوانی. الان: {fa(wallet.spin.streak)} روز.
			</p>
			<div class="mt-3 flex flex-wrap gap-2">
				{#each wallet.wheel as slot (slot.label)}
					<span class="rounded-md bg-white/10 px-2 py-1 text-xs">{slot.label}</span>
				{/each}
			</div>
			<button onclick={spin} disabled={busy || !wallet.spin.can_spin} class="mt-4 rounded-xl bg-sun px-5 py-2 font-black text-night disabled:opacity-50">
				{wallet.spin.can_spin ? 'بچرخان' : 'هنوز نمی‌شود'}
			</button>
			{#if spinResult}<p class="mt-2 text-sm">آخرین جایزه: {spinResult}</p>{/if}
			{#if wallet.coupons.length}
				<p class="mt-3 text-sm text-mut">تخفیف‌های آماده: {wallet.coupons.map((c) => `${fa(c.percent)}٪`).join('، ')}</p>
			{/if}
		</section>

		<section class="rounded-2xl border border-white/10 bg-white/5 p-5">
			<h2 class="mb-3 font-black">کد دعوت دوست</h2>
			<p class="mb-3 text-sm text-mut">اگر دوستت کد دعوت داده، اینجا ثبت کن (فقط یک بار).</p>
			<div class="flex gap-2">
				<input bind:value={friendCode} placeholder="ABC123" dir="ltr" class="flex-1 rounded-lg bg-night/60 px-3 py-2 font-mono uppercase" />
				<button onclick={claim} disabled={busy || friendCode.length < 6} class="rounded-xl bg-white/10 px-4 font-bold disabled:opacity-50">ثبت</button>
			</div>
		</section>
	</div>

	<section class="mt-8">
		<h2 class="mb-3 font-black">تاریخچهٔ کیف پول</h2>
		{#if wallet.ledger.length === 0}
			<p class="text-mut">هنوز تراکنشی ثبت نشده است.</p>
		{:else}
			<ul class="divide-y divide-white/10 rounded-2xl border border-white/10 bg-white/5">
				{#each wallet.ledger as row, i (i)}
					<li class="flex items-center gap-4 px-5 py-3">
						<span class="flex-1">{row.reason}</span>
						<span class="text-xs text-mut">{dateFa(row.created)}</span>
						<span class="font-black {row.amount < 0 ? 'text-red-300' : 'text-emerald-300'}">{row.amount < 0 ? '−' : '+'}{fa(Math.abs(row.amount))}</span>
					</li>
				{/each}
			</ul>
		{/if}
	</section>
{:else}
	<p class="mt-6 text-mut">در حال بارگذاری…</p>
{/if}
