<script lang="ts">
	/** One multiple-choice question. Reports the result once, when the learner picks. */
	let {
		question,
		options,
		answer,
		onresult
	}: {
		question: string;
		options: string[];
		answer: string;
		onresult?: (correct: boolean) => void;
	} = $props();

	let picked = $state<string | null>(null);

	function pick(option: string) {
		if (picked !== null) return;
		picked = option;
		onresult?.(option === answer);
	}
</script>

<div class="rounded-xl border border-white/10 bg-night/40 p-4">
	<p class="mb-3 font-bold" dir="ltr" lang="en">{question}</p>
	<div class="grid gap-2 sm:grid-cols-2">
		{#each options as option (option)}
			<button
				type="button"
				disabled={picked !== null}
				onclick={() => pick(option)}
				class="rounded-lg border px-3 py-2 text-start text-sm transition
					{picked === null ? 'border-white/15 hover:bg-white/10' : ''}
					{picked !== null && option === answer ? 'border-emerald-400 bg-emerald-400/15' : ''}
					{picked === option && option !== answer ? 'border-red-400 bg-red-400/15' : ''}"
			>
				{option}
			</button>
		{/each}
	</div>
	{#if picked !== null}
		<p class="mt-2 text-sm {picked === answer ? 'text-emerald-300' : 'text-red-300'}">
			{picked === answer ? 'درست است.' : `پاسخ درست: ${answer}`}
		</p>
	{/if}
</div>
