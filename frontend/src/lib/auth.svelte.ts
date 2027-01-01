import PocketBase from 'pocketbase';
import { env } from '$env/dynamic/public';

const pbUrl = env.PUBLIC_POCKETBASE_URL || 'http://localhost:8090';

/** One PocketBase client for the whole browser session. */
export const pb = new PocketBase(pbUrl);

/** Signed-in state, shared by every page. */
class Auth {
	user = $state(pb.authStore.record);
	token = $state(pb.authStore.token);

	get signedIn() {
		return Boolean(this.token && this.user);
	}

	async login(email: string, password: string) {
		await pb.collection('users').authWithPassword(email, password);
		this.sync();
	}

	async register(email: string, password: string, name: string) {
		await pb.collection('users').create({
			email,
			password,
			passwordConfirm: password,
			name
		});
		await this.login(email, password);
	}

	logout() {
		pb.authStore.clear();
		this.sync();
	}

	private sync() {
		this.user = pb.authStore.record;
		this.token = pb.authStore.token;
	}
}

export const auth = new Auth();
