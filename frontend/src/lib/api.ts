import { env } from '$env/dynamic/public';
import { auth } from '$lib/auth.svelte';

export type Lang = 'de' | 'en' | 'tr' | 'fr' | 'es' | 'ru' | 'ar';
export type Level = 'A1' | 'A2' | 'B1' | 'B2' | 'C1' | 'C2';

export interface Language {
	code: Lang;
	name: string;
}

export interface Topic {
	id: string;
	title: string;
	level: Level;
	position: number;
}

export interface TopicProgress {
	topic: string;
	done: boolean;
	score: number;
}

export interface WalletEntry {
	reason: string;
	amount: number;
	created: string;
}

export interface Wallet {
	balance: number;
	entries: WalletEntry[];
}

export class ApiError extends Error {
	constructor(
		public status: number,
		message: string
	) {
		super(message);
	}
}

const base = (env.PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');

/** Calls the FastAPI backend. Sends the signed-in user's token when there is one. */
export async function api<T>(path: string, init: RequestInit = {}, fetcher: typeof fetch = fetch): Promise<T> {
	const headers = new Headers(init.headers);
	if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
	if (auth.token) headers.set('Authorization', `Bearer ${auth.token}`);

	const res = await fetcher(`${base}${path}`, { ...init, headers });
	if (!res.ok) {
		let message = res.statusText;
		try {
			const body = await res.json();
			if (typeof body.detail === 'string') message = body.detail;
		} catch {
			// body was not JSON; keep the status text
		}
		throw new ApiError(res.status, message);
	}
	return (await res.json()) as T;
}

export const getLanguages = (fetcher?: typeof fetch) => api<Language[]>('/api/languages', {}, fetcher);

export const getTopics = (lang: Lang, level?: Level, fetcher?: typeof fetch) => {
	const query = new URLSearchParams({ lang });
	if (level) query.set('level', level);
	return api<Topic[]>(`/api/topics?${query}`, {}, fetcher);
};

export const getProgress = () => api<TopicProgress[]>('/api/progress');

export const saveProgress = (p: TopicProgress) =>
	api<TopicProgress>('/api/progress', { method: 'PUT', body: JSON.stringify(p) });

export const getWallet = () => api<Wallet>('/api/wallet');
