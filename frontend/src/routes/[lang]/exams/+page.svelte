<script lang="ts">
	import { LANG_NAMES } from '$lib/api';

	let { data } = $props();
</script>

<svelte:head>
	<title>زبان تو | آزمون‌ها</title>
</svelte:head>

<a href="/{data.lang}" class="text-sm text-mut hover:text-ink">← درس‌های {LANG_NAMES[data.lang]}</a>
<h1 class="mt-3 text-3xl font-black">آزمون‌های نمونه</h1>
<p class="mt-2 text-mut">هر بخش زمان جداگانه دارد، مثل آزمون واقعی.</p>

{#if data.exams.length === 0}
	<p class="mt-8 text-mut">برای این زبان آزمونی ثبت نشده است.</p>
{/if}

<ul class="mt-6 grid gap-3 sm:grid-cols-2">
	{#each data.exams as exam (exam.id)}
		<li>
			<a href="/{data.lang}/exams/{exam.id}" class="block rounded-2xl border border-white/10 bg-white/5 p-5 hover:bg-white/10">
				<span class="text-xs text-mut">{exam.exam === 'cam' ? 'Cambridge' : 'TORFL'} · {exam.level}</span>
				<span class="mt-1 block font-black">{exam.name}</span>
				<span class="mt-2 block text-xs text-mut">
					{Object.entries(exam.minutes).map(([k, v]) => `${k}: ${v} دقیقه`).join(' · ')}
				</span>
			</a>
		</li>
	{/each}
</ul>
