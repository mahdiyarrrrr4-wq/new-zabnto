<script lang="ts">
	import { LANG_NAMES, LEVELS } from '$lib/api';
	import { fa } from '$lib/format';

	let { data } = $props();
</script>

<svelte:head>
	<title>زبان تو | داستان‌ها</title>
</svelte:head>

<a href="/{data.lang}" class="text-sm text-mut hover:text-ink">← درس‌های {LANG_NAMES[data.lang]}</a>
<h1 class="mt-3 text-3xl font-black">داستان‌ها</h1>

<nav class="mt-5 flex flex-wrap gap-2">
	<a href="/{data.lang}/stories" class="rounded-full border px-4 py-1.5 text-sm font-bold {data.level ? 'border-white/20' : 'border-sun bg-sun text-night'}">همه</a>
	{#each LEVELS as lvl (lvl)}
		<a href="/{data.lang}/stories?level={lvl}" class="rounded-full border px-4 py-1.5 text-sm font-bold {data.level === lvl ? 'border-sun bg-sun text-night' : 'border-white/20'}">{lvl}</a>
	{/each}
</nav>

<ul class="mt-6 grid gap-3 sm:grid-cols-2">
	{#each data.stories as story, i (story.id)}
		<li>
			<a href="/{data.lang}/stories/{story.id}" class="block rounded-2xl border border-white/10 bg-white/5 p-5 hover:bg-white/10">
				<span class="text-xs text-mut">{story.level} · {fa(i + 1)}</span>
				<span class="mt-1 block font-black" dir="ltr" lang="en">{story.title}</span>
				<span class="text-sm text-mut">{story.title_fa}</span>
				{#if !story.has_text}
					<span class="mt-2 block text-xs text-mut">متن این داستان هنوز آماده نشده است.</span>
				{/if}
			</a>
		</li>
	{/each}
</ul>
