<script lang="ts">
	import { auth } from '$lib/auth.svelte';
	import { goto } from '$app/navigation';

	let mode = $state<'login' | 'register'>('login');
	let email = $state('');
	let password = $state('');
	let name = $state('');
	let error = $state('');
	let busy = $state(false);

	async function submit(e: SubmitEvent) {
		e.preventDefault();
		error = '';
		busy = true;
		try {
			if (mode === 'login') await auth.login(email, password);
			else await auth.register(email, password, name);
			await goto('/');
		} catch {
			error = mode === 'login' ? 'ایمیل یا رمز درست نیست.' : 'ثبت‌نام انجام نشد. اطلاعات را بررسی کن.';
		} finally {
			busy = false;
		}
	}
</script>

<svelte:head>
	<title>زبان تو | ورود</title>
</svelte:head>

<div class="mx-auto max-w-md rounded-2xl border border-white/10 bg-white/5 p-6">
	<div class="mb-5 flex gap-2">
		<button
			class="flex-1 rounded-xl py-2 font-bold {mode === 'login' ? 'bg-sun text-night' : 'bg-white/10'}"
			onclick={() => (mode = 'login')}>ورود</button
		>
		<button
			class="flex-1 rounded-xl py-2 font-bold {mode === 'register' ? 'bg-sun text-night' : 'bg-white/10'}"
			onclick={() => (mode = 'register')}>ثبت‌نام</button
		>
	</div>

	<form onsubmit={submit} class="grid gap-3">
		{#if mode === 'register'}
			<label class="grid gap-1 text-sm">
				نام
				<input bind:value={name} required minlength="2" class="rounded-lg bg-night/60 px-3 py-2" />
			</label>
		{/if}
		<label class="grid gap-1 text-sm">
			ایمیل
			<input type="email" bind:value={email} required class="rounded-lg bg-night/60 px-3 py-2" dir="ltr" />
		</label>
		<label class="grid gap-1 text-sm">
			رمز عبور
			<input
				type="password"
				bind:value={password}
				required
				minlength="8"
				autocomplete={mode === 'login' ? 'current-password' : 'new-password'}
				class="rounded-lg bg-night/60 px-3 py-2"
				dir="ltr"
			/>
		</label>

		{#if error}
			<p role="alert" class="text-sm text-red-300">{error}</p>
		{/if}

		<button
			type="submit"
			disabled={busy}
			class="mt-2 rounded-xl bg-sun py-2.5 font-black text-night disabled:opacity-60"
		>
			{mode === 'login' ? 'ورود' : 'ساخت حساب'}
		</button>
	</form>
</div>
