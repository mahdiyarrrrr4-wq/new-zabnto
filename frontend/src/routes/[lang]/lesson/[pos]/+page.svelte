<script lang="ts">
	import { addActivity, saveProgress, getProgress, LANG_NAMES } from '$lib/api';
	import { auth } from '$lib/auth.svelte';
	import { errorText, fa } from '$lib/format';
	import Quiz from '$lib/components/Quiz.svelte';
	import Flashcard from '$lib/components/Flashcard.svelte';

	let { data } = $props();
	const lesson = $derived(data.lesson);
	const body = $derived(lesson.body);

	// Practice banks for this lesson, in a fixed order. Each kind is a separate list.
	const banks = $derived(lesson.practice[String(lesson.position)] ?? {});
	const grammarPractice = $derived(
		(banks.gp as [string, string[], string][] | undefined) ?? []
	);
	const notes = $derived((banks.M as string | undefined) ?? '');
	const examples = $derived((banks.ex as unknown[] | undefined) ?? []);

	let results = $state<boolean[]>([]);
	let done = $state(false);
	let message = $state('');
	let busy = $state(false);

	const answered = $derived(results.length);
	const correct = $derived(results.filter(Boolean).length);
	const total = $derived((body?.g.length ?? 0) + grammarPractice.length);

	function record(ok: boolean) {
		results = [...results, ok];
	}

	async function finish() {
		busy = true;
		message = '';
		try {
			const score = total ? Math.round((correct / total) * 100) : 100;
			if (auth.signedIn) {
				await saveProgress(lesson.id, true, score);
				await addActivity(10 + Math.round(score / 10));
			}
			done = true;
		} catch (e) {
			message = errorText(e, 'پیشرفت ذخیره نشد. دوباره تلاش کن.');
		} finally {
			busy = false;
		}
	}
</script>

<svelte:head>
	<title>زبان تو | {lesson.title}</title>
</svelte:head>

<a href="/{data.lang}" class="text-sm text-mut hover:text-ink">← درس‌های {LANG_NAMES[data.lang]}</a>
<p class="mt-3 text-sm text-mut">درس {fa(lesson.position + 1)} · سطح {lesson.level}</p>
<h1 class="text-3xl font-black" dir="ltr" lang="en">{lesson.title}</h1>
{#if lesson.title_fa && lesson.title_fa !== lesson.title}
	<p class="mt-1 text-mut">{lesson.title_fa}</p>
{/if}

{#if !body}
	<div class="mt-8 rounded-2xl border border-white/10 bg-white/5 p-6">
		<p class="text-mut">متن کامل این درس هنوز آماده نشده است. تمرین‌های زیر را انجام بده.</p>
	</div>
{/if}

{#if body && body.w.length}
	<section class="mt-8">
		<h2 class="mb-3 text-xl font-black">واژه‌ها</h2>
		<div class="grid gap-3 sm:grid-cols-3 md:grid-cols-4">
			{#each body.w as [word, meaning] (word)}
				<Flashcard front={word} back={meaning} />
			{/each}
		</div>
	</section>
{/if}

{#if body && body.x.length}
	<section class="mt-8">
		<h2 class="mb-3 text-xl font-black">عبارت‌های کاربردی</h2>
		<ul class="divide-y divide-white/10 rounded-2xl border border-white/10 bg-white/5">
			{#each body.x as [phrase, meaning] (phrase)}
				<li class="grid gap-1 px-5 py-3 sm:grid-cols-2">
					<span class="font-bold" dir="ltr" lang="en">{phrase}</span>
					<span>{meaning}</span>
				</li>
			{/each}
		</ul>
	</section>
{/if}

{#if body && body.g.length}
	<section class="mt-8">
		<h2 class="mb-3 text-xl font-black">تمرین</h2>
		<div class="grid gap-3">
			{#each body.g as [question, meaning, options] (question)}
				<Quiz {question} options={options} answer={meaning} onresult={record} />
			{/each}
		</div>
	</section>
{/if}

{#if grammarPractice.length}
	<section class="mt-8">
		<h2 class="mb-3 text-xl font-black">تمرین دستور زبان</h2>
		<div class="grid gap-3">
			{#each grammarPractice as [question, options, answer] (question)}
				<Quiz {question} options={options} {answer} onresult={record} />
			{/each}
		</div>
	</section>
{/if}

{#if notes}
	<section class="mt-8 rounded-2xl border border-white/10 bg-white/5 p-5">
		<h2 class="mb-2 font-black">یادداشت</h2>
		<p class="leading-8 text-mut">{notes}</p>
	</section>
{/if}

{#if examples.length}
	<section class="mt-8">
		<h2 class="mb-3 text-xl font-black">نمونه‌ها</h2>
		<ul class="list-disc space-y-1 ps-6 text-mut">
			{#each examples as ex, i (i)}
				<li>{typeof ex === 'string' ? ex : JSON.stringify(ex)}</li>
			{/each}
		</ul>
	</section>
{/if}

<div class="mt-10 flex flex-wrap items-center gap-4 border-t border-white/10 pt-6">
	{#if total > 0}
		<p class="text-mut">{fa(answered)} از {fa(total)} تمرین · {fa(correct)} درست</p>
	{/if}
	<div class="flex-1"></div>
	{#if done}
		<p class="font-black text-emerald-300">درس تمام شد.</p>
		<a href="/{data.lang}" class="rounded-xl bg-sun px-5 py-2.5 font-black text-night">درس بعدی</a>
	{:else}
		<button onclick={finish} disabled={busy} class="rounded-xl bg-sun px-5 py-2.5 font-black text-night disabled:opacity-60">
			{auth.signedIn ? 'ثبت پایان درس' : 'پایان درس'}
		</button>
	{/if}
</div>
{#if message}
	<p role="alert" class="mt-3 text-sm text-red-300">{message}</p>
{/if}
