<script lang="ts">
	import { onDestroy } from 'svelte';
	import { auth } from '$lib/auth.svelte';
	import { answerRace, createRace, getRace, joinRace, LANG_NAMES, LEVELS, startRace, type Lang, type Level, type Race } from '$lib/api';
	import { errorText, fa } from '$lib/format';

	let race = $state<Race | null>(null);
	const cur = $derived(race?.current ?? null);
	let code = $state('');
	let joinCode = $state('');
	let lang = $state<Lang>('de');
	let level = $state<Level | ''>('');
	let count = $state(10);
	let message = $state('');
	let busy = $state(false);
	let answered = $state<number | null>(null);
	let timer: ReturnType<typeof setInterval> | undefined;

	function watch(c: string) {
		code = c;
		clearInterval(timer);
		timer = setInterval(async () => {
			try {
				race = await getRace(code);
			} catch {
				clearInterval(timer);
			}
		}, 500);
	}

	async function run(fn: () => Promise<Race>) {
		busy = true;
		message = '';
		try {
			race = await fn();
			answered = null;
			watch(race.code);
		} catch (e) {
			message = errorText(e);
		} finally {
			busy = false;
		}
	}

	const create = () => run(() => createRace(lang, level, count));
	const join = () => run(() => joinRace(joinCode.trim().toUpperCase()));
	const start = () => run(() => startRace(code));

	async function choose(choice: number) {
		if (!cur || answered !== null) return;
		answered = choice;
		try {
			const r = await answerRace(code, cur.index, choice);
			race = r;
			message = r.correct ? 'اول شدی!' : '';
		} catch (e) {
			message = errorText(e);
		}
	}

	onDestroy(() => clearInterval(timer));
</script>

<svelte:head>
	<title>زبان تو | مسابقه</title>
</svelte:head>

<h1 class="text-3xl font-black">مسابقهٔ سرعت</h1>
<p class="mt-2 text-mut">هر سوال برای همه هم‌زمان نمایش داده می‌شود. اولین پاسخ درست امتیاز می‌گیرد.</p>

{#if !auth.signedIn}
	<p class="mt-6 rounded-xl bg-white/5 p-4">برای مسابقه باید وارد شوی.</p>
	<a href="/login" class="mt-3 inline-block rounded-xl bg-sun px-5 py-2 font-black text-night">ورود</a>
{:else if !race}
	<div class="mt-8 grid gap-6 md:grid-cols-2">
		<section class="rounded-2xl border border-white/10 bg-white/5 p-5">
			<h2 class="mb-3 font-black">ساخت اتاق</h2>
			<div class="grid gap-3">
				<label class="grid gap-1 text-sm">
					زبان
					<select bind:value={lang} class="rounded-lg bg-night/60 px-3 py-2">
						{#each Object.entries(LANG_NAMES) as [code, name] (code)}
							<option value={code}>{name}</option>
						{/each}
					</select>
				</label>
				<label class="grid gap-1 text-sm">
					سطح
					<select bind:value={level} class="rounded-lg bg-night/60 px-3 py-2">
						<option value="">همه</option>
						{#each LEVELS as lvl (lvl)}
							<option value={lvl}>{lvl}</option>
						{/each}
					</select>
				</label>
				<label class="grid gap-1 text-sm">
					تعداد سوال: {fa(count)}
					<input type="range" min="3" max="30" bind:value={count} />
				</label>
				<button onclick={create} disabled={busy} class="rounded-xl bg-sun py-2.5 font-black text-night disabled:opacity-60">ساخت اتاق</button>
			</div>
		</section>

		<section class="rounded-2xl border border-white/10 bg-white/5 p-5">
			<h2 class="mb-3 font-black">ورود با کد</h2>
			<div class="flex gap-2">
				<input bind:value={joinCode} maxlength="6" placeholder="ABC123" dir="ltr" class="flex-1 rounded-lg bg-night/60 px-3 py-2 font-mono uppercase" />
				<button onclick={join} disabled={busy || joinCode.length < 6} class="rounded-xl bg-white/10 px-4 font-bold disabled:opacity-50">ورود</button>
			</div>
		</section>
	</div>
	{#if message}<p role="alert" class="mt-4 text-red-300">{message}</p>{/if}
{:else}
	<section class="mt-6 rounded-2xl border border-white/10 bg-white/5 p-6">
		<div class="flex flex-wrap items-center gap-3 text-sm text-mut">
			<span>کد اتاق:</span>
			<span class="font-mono text-xl font-black text-ink" dir="ltr">{race.code}</span>
			<span>· {race.status === 'waiting' ? 'منتظر شروع' : race.status === 'running' ? 'در حال بازی' : 'پایان'}</span>
		</div>

		{#if race.status === 'waiting'}
			<p class="mt-6 text-mut">دوستانت را با این کد دعوت کن.</p>
			{#if race.is_host}
				<button onclick={start} disabled={busy} class="mt-4 rounded-xl bg-sun px-5 py-2.5 font-black text-night">شروع بازی</button>
			{/if}
		{/if}

		{#if cur}
			<div class="mt-6">
				<p class="text-sm text-mut">
					{#if cur.phase === 'open' && cur.starts_in > 0}
						شروع تا {fa(Math.ceil(cur.starts_in))} ثانیه
					{:else if cur.phase === 'open'}
						{fa(Math.ceil(cur.seconds_left))} ثانیه مانده · سوال {fa(cur.index + 1)} از {fa(race.total)}
					{:else}
						جواب درست: {cur.answer !== null ? cur.options[cur.answer] : ''}
						{#if race?.winner}
							· امتیاز با {race?.players.find((p) => p.id === race?.winner)?.name ?? 'یک بازیکن'}
						{:else}
							· کسی پاسخ درست نداد
						{/if}
					{/if}
				</p>
				<p class="mt-3 text-2xl font-black" dir="ltr" lang="en">{cur.prompt}</p>
				<div class="mt-4 grid gap-2 sm:grid-cols-2">
					{#each cur.options as option, i (i)}
						<button
							onclick={() => choose(i)}
							disabled={cur.phase !== 'open' || cur.starts_in > 0 || answered !== null}
							class="rounded-xl border px-4 py-3 text-start disabled:opacity-80
								{cur.phase === 'gap' && cur.answer === i ? 'border-emerald-400 bg-emerald-400/15' : 'border-white/15'}
								{answered === i && cur.phase === 'open' ? 'border-sun' : ''}"
						>
							{option}
						</button>
					{/each}
				</div>
			</div>
		{/if}

		{#if race.status === 'ended'}
			<p class="mt-6 text-xl font-black">بازی تمام شد.</p>
		{/if}

		{#if race.players.length}
			<ol class="mt-6 divide-y divide-white/10 rounded-xl border border-white/10">
				{#each race.players as p, i (p.id)}
					<li class="flex items-center gap-3 px-4 py-2">
						<span class="w-6 text-center text-mut">{fa(i + 1)}</span>
						<span class="flex-1">{p.avatar} {p.name}</span>
						<span class="font-black">{fa(p.score)}</span>
					</li>
				{/each}
			</ol>
		{/if}
	</section>
	{#if message}<p role="status" class="mt-3 text-sun">{message}</p>{/if}
	<button onclick={() => { clearInterval(timer); race = null; code = ''; }} class="mt-4 text-sm text-mut hover:text-ink">خروج از اتاق</button>
{/if}
