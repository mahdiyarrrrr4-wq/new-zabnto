<script lang="ts">
	import { onDestroy } from 'svelte';
	import { LANG_NAMES, type Task } from '$lib/api';
	import { fa } from '$lib/format';

	let { data } = $props();
	const exam = $derived(data.exam);
	const sections = $derived(Object.keys(exam.sections));

	let active = $state('');
	let started = $state<Record<string, number>>({});
	let locked = $state<Record<string, boolean>>({});
	let now = $state(Date.now());
	let picks = $state<Record<string, number | undefined>>({});
	let timer: ReturnType<typeof setInterval> | undefined;

	$effect(() => {
		if (!active && sections.length) active = sections[0];
	});

	function tasks(section: string): Task[] {
		return (exam.sections[section] as Task[]) ?? [];
	}

	/** Multiple-choice items: [question, options, answer index]. */
	function items(task: Task): [string, string[], number][] {
		if (task.k !== 'abc' || !Array.isArray(task.q)) return [];
		return task.q.filter((q): q is [string, string[], number] => Array.isArray(q) && Array.isArray(q[1]) && typeof q[2] === 'number');
	}

	function remaining(section: string) {
		const minutes = exam.minutes[section] ?? 0;
		if (!started[section]) return minutes * 60;
		return Math.max(0, minutes * 60 - Math.floor((now - started[section]) / 1000));
	}

	function clock(seconds: number) {
		const m = Math.floor(seconds / 60);
		const s = String(seconds % 60).padStart(2, '0');
		return `${fa(m)}:${fa(Number(s))}`;
	}

	function start(section: string) {
		started = { ...started, [section]: Date.now() };
		now = Date.now();
		timer ??= setInterval(() => {
			now = Date.now();
			for (const s of Object.keys(started)) {
				if (remaining(s) === 0) locked = { ...locked, [s]: true };
			}
		}, 1000);
	}

	function pick(key: string, index: number) {
		if (locked[active]) return;
		picks = { ...picks, [key]: index };
	}

	const score = $derived.by(() => {
		let right = 0;
		let total = 0;
		for (const section of sections) {
			for (const task of tasks(section)) {
				for (const [i, [, , answer]] of items(task).entries()) {
					total += 1;
					if (picks[`${section}:${task.t?.slice(0, 20)}:${i}`] === answer) right += 1;
				}
			}
		}
		return { right, total };
	});

	function key(section: string, task: Task, i: number) {
		return `${section}:${task.t?.slice(0, 20)}:${i}`;
	}

	onDestroy(() => clearInterval(timer));
</script>

<svelte:head>
	<title>زبان تو | {exam.name}</title>
</svelte:head>

<a href="/{data.lang}/exams" class="text-sm text-mut hover:text-ink">← آزمون‌ها</a>
<h1 class="mt-3 text-3xl font-black">{exam.name}</h1>
<p class="text-mut">{LANG_NAMES[data.lang]} · سطح {exam.level}</p>

<nav class="mt-6 flex flex-wrap gap-2" aria-label="بخش‌ها">
	{#each sections as s (s)}
		<button
			onclick={() => (active = s)}
			class="rounded-full border px-4 py-1.5 text-sm font-bold {active === s ? 'border-sun bg-sun text-night' : 'border-white/20'}"
		>
			بخش {s} · {fa(exam.minutes[s] ?? 0)} دقیقه
		</button>
	{/each}
</nav>

{#if active}
	<section class="mt-6 rounded-2xl border border-white/10 bg-white/5 p-5">
		<div class="flex flex-wrap items-center gap-4">
			<p class="font-black">بخش {active}</p>
			<p class="font-mono text-lg">{clock(remaining(active))}</p>
			{#if !started[active]}
				<button onclick={() => start(active)} class="rounded-xl bg-sun px-4 py-2 font-black text-night">شروع بخش</button>
			{:else if locked[active] || remaining(active) === 0}
				<span class="text-sm text-red-300">زمان این بخش تمام شد.</span>
			{/if}
		</div>

		{#if started[active]}
			<div class="mt-5 space-y-5">
				{#each tasks(active) as task, ti (ti)}
					{#if task.t}
						<p class="whitespace-pre-line leading-7 text-mut">{task.t}</p>
					{/if}
					{#each items(task) as [question, options, _answer], i (i)}
						<div class="rounded-xl border border-white/10 bg-night/40 p-4">
							<p class="mb-3 font-bold">{question}</p>
							<div class="grid gap-2 sm:grid-cols-2">
								{#each options as option, oi (oi)}
									<button
										disabled={locked[active]}
										onclick={() => pick(key(active, task, i), oi)}
										class="rounded-lg border px-3 py-2 text-start text-sm {picks[key(active, task, i)] === oi ? 'border-sun bg-sun/20' : 'border-white/15 hover:bg-white/10'}"
									>
										{option}
									</button>
								{/each}
							</div>
						</div>
					{/each}
					{#if items(task).length === 0 && task.k !== 'abc'}
						<p class="text-sm text-mut">این تمرین ({task.k}) در نسخهٔ جدید هنوز پاسخ‌دهی ندارد؛ متن آن را بخوان.</p>
					{/if}
				{/each}
			</div>
		{/if}
	</section>

	{#if Object.values(picks).some((v) => v !== undefined)}
		<p class="mt-4 text-mut">
			امتیاز تمرین‌های چندگزینه‌ای: {fa(score.right)} از {fa(score.total)}
		</p>
	{/if}
{/if}
