<script lang="ts">
	import type { Level } from '$lib/api';

	let { data } = $props();

	const levels: Level[] = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];
</script>

<svelte:head>
	<title>زبان تو | درس‌های {data.lang}</title>
</svelte:head>

<a href="/" class="text-sm text-mut hover:text-ink">← همهٔ زبان‌ها</a>

<h1 class="mt-3 text-3xl font-black">درس‌ها</h1>

<nav class="mt-5 flex flex-wrap gap-2" aria-label="سطح">
	<a
		href="/{data.lang}"
		class="rounded-full border px-4 py-1.5 text-sm font-bold {data.level
			? 'border-white/20'
			: 'border-sun bg-sun text-night'}">همه</a
	>
	{#each levels as lvl (lvl)}
		<a
			href="/{data.lang}?level={lvl}"
			class="rounded-full border px-4 py-1.5 text-sm font-bold {data.level === lvl
				? 'border-sun bg-sun text-night'
				: 'border-white/20'}">{lvl}</a
		>
	{/each}
</nav>

{#if data.topics.length === 0}
	<p class="mt-8 text-mut">هنوز درسی برای این زبان ثبت نشده است.</p>
{:else}
	<ol class="mt-6 divide-y divide-white/10 rounded-2xl border border-white/10 bg-white/5">
		{#each data.topics as topic, i (topic.id)}
			<li class="flex items-center gap-4 px-5 py-4">
				<span class="w-8 text-center text-sm text-mut">{i + 1}</span>
				<span class="flex-1 font-bold">{topic.title}</span>
				<span class="rounded-md bg-white/10 px-2 py-0.5 text-xs font-bold">{topic.level}</span>
			</li>
		{/each}
	</ol>
{/if}
