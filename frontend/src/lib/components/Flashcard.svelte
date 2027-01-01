<script lang="ts">
	/** A flip card: the target word on the front, its Persian meaning on the back. */
	let { front, back }: { front: string; back: string } = $props();
	let flipped = $state(false);
</script>

<button
	type="button"
	onclick={() => (flipped = !flipped)}
	class="flex min-h-20 flex-col items-center justify-center rounded-xl border border-white/10 bg-white/5 p-3 text-center transition hover:bg-white/10"
	aria-pressed={flipped}
>
	{#if flipped}
		<span class="font-bold">{back}</span>
	{:else}
		<span class="font-bold" dir="ltr" lang="en">{front}</span>
	{/if}
	<span class="mt-1 text-xs text-mut">{flipped ? 'برگرد' : 'برای دیدن معنی بزن'}</span>
</button>
