<script lang="ts">
	let { data } = $props();
</script>

<svelte:head>
	<title>زبان تو | انتخاب زبان</title>
</svelte:head>

<section class="mb-8">
	<h1 class="text-3xl font-black">چه زبانی یاد بگیریم؟</h1>
	<p class="mt-2 text-mut">هفت زبان، با توضیح فارسی. درس‌ها از A1 تا C2.</p>
</section>

<ul class="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4">
	{#each data.languages as lang (lang.code)}
		<li>
			<a
				href="/{lang.code}"
				class="block rounded-2xl border border-white/10 bg-white/5 p-5 text-center font-bold transition hover:-translate-y-0.5 hover:bg-white/10"
			>
				{lang.name}
			</a>
		</li>
	{/each}
</ul>
