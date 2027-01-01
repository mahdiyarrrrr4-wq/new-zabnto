import PocketBase from 'pocketbase';
import { env } from '$env/dynamic/public';
import type { Me } from '$lib/api';

const pbUrl = env.PUBLIC_POCKETBASE_URL || 'http://localhost:8090';

/** One PocketBase client for the whole browser session (sign-in and sign-up only). */
export const pb = new PocketBase(pbUrl);

/** Signed-in state shared by every page. `me` comes from the API (role, ref code, subscription). */
class Auth {
	token = $state(pb.authStore.token);
	user = $state(pb.authStore.record);
	me = $state<Me | null>(null);

	get signedIn() {
		return Boolean(this.token && this.user);
	}

	get isAdmin() {
		return this.me?.role === 'admin';
	}

	async login(email: string, password: string) {
		await pb.collection('users').authWithPassword(email, password);
		this.sync();
	}

	/** Google sign-in. Enable the Google provider in PocketBase (Settings > Auth providers) first. */
	async loginWithGoogle() {
		await pb.collection('users').authWithOAuth2({ provider: 'google' });
		this.sync();
	}

	async register(email: string, password: string, name: string) {
		await pb.collection('users').create({ email, password, passwordConfirm: password, name });
		await this.login(email, password);
	}

	logout() {
		pb.authStore.clear();
		this.me = null;
		this.sync();
	}

	/** Called after sign-in and on load; the API is the source of truth for role and plan. */
	setMe(me: Me | null) {
		this.me = me;
	}

	sync() {
		this.user = pb.authStore.record;
		this.token = pb.authStore.token;
	}
}

export const auth = new Auth();
