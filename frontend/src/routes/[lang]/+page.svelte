<script lang="ts">
	import { LEVELS } from '$lib/api';
	import { fa } from '$lib/format';

	let { data } = $props();

	// Group lessons under their unit, in course order.
	const groups = $derived(
		data.units
			.map((u) => ({
				unit: u,
				lessons: data.lessons.filter((l) => l.unit === u.id)
			}))
			.filter((g) => g.lessons.length > 0)
	);
</script>

<svelte:head>
	<title>زبان تو | درس‌های {data.name}</title>
</svelte:head>

<a href="/" class="text-sm text-mut hover:text-ink">← همهٔ زبان‌ها</a>
<h1 class="mt-3 text-3xl font-black">درس‌های {data.name}</h1>

<nav class="mt-5 flex flex-wrap gap-2" aria-label="سطح">
	<a href="/{data.lang}" class="rounded-full border px-4 py-1.5 text-sm font-bold {data.level ? 'border-white/20' : 'border-sun bg-sun text-night'}">همه</a>
	{#each LEVELS as lvl (lvl)}
		<a href="/{data.lang}?level={lvl}" class="rounded-full border px-4 py-1.5 text-sm font-bold {data.level === lvl ? 'border-sun bg-sun text-night' : 'border-white/20'}">{lvl}</a>
	{/each}
	<a href="/{data.lang}/stories" class="mr-auto rounded-full border border-white/20 px-4 py-1.5 text-sm font-bold">داستان‌ها</a>
	<a href="/{data.lang}/exams" class="rounded-full border border-white/20 px-4 py-1.5 text-sm font-bold">آزمون‌ها</a>
</nav>

{#if groups.length === 0}
	<p class="mt-8 text-mut">هنوز درسی برای این سطح ثبت نشده است.</p>
{/if}

{#each groups as g (g.unit.id)}
	<section class="mt-6">
		<h2 class="mb-2 flex items-baseline gap-3 font-black">
			<span class="rounded-md bg-white/10 px-2 py-0.5 text-xs">{g.unit.level}</span>
			{g.unit.title}
			<span class="text-xs font-normal text-mut">{fa(g.lessons.length)} درس</span>
		</h2>
		<ol class="divide-y divide-white/10 rounded-2xl border border-white/10 bg-white/5">
			{#each g.lessons as lesson (lesson.id)}
				<li>
					<a href="/{data.lang}/lesson/{lesson.position}" class="flex items-center gap-4 px-5 py-3 hover:bg-white/5">
						<span class="w-8 text-center text-sm text-mut">{fa(lesson.position + 1)}</span>
						<span class="flex-1">
							<span class="block font-bold">{lesson.title}</span>
							{#if lesson.title_fa && lesson.title_fa !== lesson.title}
								<span class="block text-sm text-mut">{lesson.title_fa}</span>
							{/if}
						</span>
						{#if lesson.has_body}
							<span class="text-xs text-sun">درس کامل</span>
						{/if}
					</a>
				</li>
			{/each}
		</ol>
	</section>
{/each}
