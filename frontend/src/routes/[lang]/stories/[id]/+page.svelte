<script lang="ts">
	import { LANG_NAMES } from '$lib/api';

	let { data } = $props();
	let showTranslation = $state(true);
	const lines = $derived(data.story.sentences?.lines ?? []);
</script>

<svelte:head>
	<title>زبان تو | {data.story.title}</title>
</svelte:head>

<a href="/{data.lang}/stories" class="text-sm text-mut hover:text-ink">← داستان‌ها</a>
<div class="mt-3 flex flex-wrap items-center gap-3">
	<h1 class="text-3xl font-black" dir="ltr" lang="en">{data.story.title}</h1>
	<span class="rounded-md bg-white/10 px-2 py-0.5 text-xs">{data.story.level}</span>
</div>
<p class="text-mut">{data.story.title_fa}</p>

{#if lines.length}
	<div class="mt-4 flex items-center gap-3">
		<label class="flex items-center gap-2 text-sm">
			<input type="checkbox" bind:checked={showTranslation} />
			نمایش ترجمهٔ فارسی
		</label>
	</div>
	<ol class="mt-6 space-y-3 rounded-2xl border border-white/10 bg-white/5 p-5">
		{#each lines as [target, persian], i (i)}
			<li class="leading-8">
				<span dir="ltr" lang={data.lang} class="block text-lg">{target}</span>
				{#if showTranslation && persian}
					<span class="block text-sm text-mut">{persian.split('|')[0]}</span>
					{#if persian.includes('|')}
						<span class="block text-xs text-sun">{persian.split('|').slice(1).join(' | ')}</span>
					{/if}
				{/if}
			</li>
		{/each}
	</ol>
{:else}
	<p class="mt-8 text-mut">متن این داستان هنوز آماده نشده است.</p>
{/if}
