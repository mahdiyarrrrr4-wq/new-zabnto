import { env } from '$env/dynamic/public';
import { auth } from '$lib/auth.svelte';

const base = (env.PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');

export type Lang = 'de' | 'en' | 'tr' | 'fr' | 'es' | 'ru' | 'ar';
export type Level = 'A1' | 'A2' | 'B1' | 'B2' | 'C1' | 'C2';
export const LEVELS: Level[] = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];
export const LANG_NAMES: Record<Lang, string> = {
	de: 'آلمانی',
	en: 'انگلیسی',
	tr: 'ترکی',
	fr: 'فرانسوی',
	es: 'اسپانیایی',
	ru: 'روسی',
	ar: 'عربی'
};

export interface Language {
	code: Lang;
	name: string;
	word_count: number;
	course_key: string;
}
export interface Unit {
	id: string;
	position: number;
	level: Level;
	title: string;
	lesson_count: number;
}
export interface LessonSummary {
	id: string;
	position: number;
	level: Level;
	title: string;
	title_fa: string;
	unit: string | null;
	has_body: boolean;
}
export type Pair = [string, string];
export interface LessonBody {
	w: Pair[];
	x: Pair[];
	g: [string, string, string[]][];
	d?: unknown;
}
export interface Lesson {
	id: string;
	position: number;
	level: Level;
	title: string;
	title_fa: string;
	body: LessonBody | null;
	practice: Record<string, Record<string, unknown>>;
}
export interface Story {
	id: string;
	level: Level;
	title: string;
	title_fa: string;
	has_text: boolean;
}
export interface StoryDetail extends Story {
	sentences: { lines: [string, string][]; questions: unknown } | null;
}
export interface ExamSummary {
	id: string;
	exam: string;
	level: Level;
	name: string;
	minutes: Record<string, number>;
}
export interface ExamDetail extends ExamSummary {
	sections: Record<string, Task[]>;
}
export interface Task {
	k: string;
	t?: string;
	q?: unknown[];
	rest?: unknown[];
}
export interface Podcast {
	id: string;
	episode: string;
	level: Level;
	title: string;
	title_fa: string;
}
export interface Me {
	id: string;
	name: string;
	email: string;
	role: 'user' | 'admin';
	ref_code: string;
	plan: string;
	pro_until: string | null;
}
export interface Stats {
	streak: number;
	today_points: number;
	lessons_done: number;
	active_days: number;
}
export interface LedgerRow {
	reason: string;
	amount: number;
	created: string;
}
export interface Wallet {
	balance: number;
	ledger: LedgerRow[];
	coupons: { id: string; percent: number; expires: string }[];
	referral: { code: string; pending: number; paid: number };
	plans: Record<'m' | 'y', { days: number; price: number }>;
	wheel: { label: string; percent: number }[];
	spin: { streak: number; need_streak: number; can_spin: boolean; next_at: string | null };
	subscription: { plan: string; until: string | null; active: boolean };
}
export interface Race {
	code: string;
	status: 'waiting' | 'running' | 'ended';
	is_host: boolean;
	total: number;
	current: {
		index: number;
		prompt: string;
		options: string[];
		phase: 'open' | 'gap';
		seconds_left: number;
		starts_in: number;
		answer: number | null;
	} | null;
	players: { id: string; name: string; avatar: string; score: number }[];
	winner: string | null;
}

export class ApiError extends Error {
	constructor(
		public status: number,
		public code: string,
		public body: unknown
	) {
		super(code);
	}
}

/** Calls the API. Sends the signed-in user's token when there is one. */
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
	const headers = new Headers(init.headers);
	if (init.body !== undefined && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
	if (auth.token) headers.set('Authorization', `Bearer ${auth.token}`);

	const res = await fetch(`${base}${path}`, { ...init, headers });
	if (!res.ok) {
		let body: unknown = null;
		try {
			body = await res.json();
		} catch {
			// not JSON
		}
		const detail = (body as { detail?: unknown })?.detail;
		const code =
			typeof detail === 'string' ? detail : typeof (detail as { code?: string })?.code === 'string' ? (detail as { code: string }).code : res.statusText;
		throw new ApiError(res.status, code, detail ?? body);
	}
	if (res.status === 204) return undefined as T;
	return (await res.json()) as T;
}

const post = <T>(path: string, body?: unknown) =>
	api<T>(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) });
const put = <T>(path: string, body: unknown) => api<T>(path, { method: 'PUT', body: JSON.stringify(body) });

export const getLanguages = () => api<Language[]>('/api/languages');
export const getUnits = (lang: Lang) => api<Unit[]>(`/api/languages/${lang}/units`);
export const getLessons = (lang: Lang, level?: Level) =>
	api<LessonSummary[]>(`/api/languages/${lang}/lessons${level ? `?level=${level}` : ''}`);
export const getLesson = (lang: Lang, position: number) => api<Lesson>(`/api/languages/${lang}/lessons/${position}`);
export const getStories = (lang: Lang) => api<Story[]>(`/api/languages/${lang}/stories`);
export const getStory = (id: string) => api<StoryDetail>(`/api/stories/${id}`);
export const getExams = (lang: Lang) => api<ExamSummary[]>(`/api/languages/${lang}/exams`);
export const getExam = (id: string) => api<ExamDetail>(`/api/exams/${id}`);
export const getPodcasts = (lang: Lang) => api<Podcast[]>(`/api/languages/${lang}/podcasts`);
export const getSpeechStatus = () => api<{ available: boolean }>('/api/speech/status');

export const getMe = () => api<Me>('/api/me');
export const getStats = () => api<Stats>('/api/stats');
export const getProgress = () => api<{ lesson: string; done: boolean; score: number }[]>('/api/progress');
export const saveProgress = (lesson: string, done: boolean, score: number) => put('/api/progress', { lesson, done, score });
export const addActivity = (points: number) => post<{ points: number }>('/api/activity', { points });

export const getWallet = () => api<Wallet>('/api/wallet');
export const redeemCode = (code: string) => post<{ added: number; balance: number }>('/api/wallet/redeem', { code });
export const buyPlan = (plan: 'm' | 'y', opts: { to?: string; coupon?: string } = {}) =>
	post<{ paid: number; until: string; gift_to: string | null; referral_reward: number }>('/api/wallet/buy', { plan, ...opts });
export const sendMoney = (to: string, amount: number) => post<{ balance: number; to: string }>('/api/wallet/send', { to, amount });
export const spinWheel = () => post<{ label: string; percent: number; slot: number }>('/api/wallet/spin');
export const claimReferral = (code: string) => post<{ inviter: string }>('/api/referrals/claim', { code });
export const requestCard = (plan: 'm' | 'y') => post<{ id: string; status: string; amount: number }>('/api/wallet/card-request', { plan });

export const createRace = (language: Lang, level: Level | '', questions: number) =>
	post<Race>('/api/race', { language, level: level || null, questions });
export const joinRace = (code: string) => post<Race>(`/api/race/${code}/join`);
export const startRace = (code: string) => post<Race>(`/api/race/${code}/start`);
export const getRace = (code: string) => api<Race>(`/api/race/${code}`);
export const answerRace = (code: string, index: number, choice: number) =>
	post<Race & { correct: boolean }>(`/api/race/${code}/answer`, { index, choice });

export const adminOverview = () =>
	api<{ members: number; purchases: number; revenue: number; pending_card_requests: number; unused_codes: number }>('/api/admin/overview');
export const adminPurchases = () =>
	api<{ id: string; created: string; buyer: string; plan: string; days: number; amount: number; via: string; discount: number }[]>('/api/admin/purchases');
export const adminUsers = (q: string) =>
	api<{ id: string; name: string; email: string; phone: string; role: string; plan: string; pro_until: string | null; balance: number }[]>(
		`/api/admin/users?q=${encodeURIComponent(q)}`
	);
export const adminAdjust = (user: string, amount: number, reason: string) =>
	post<{ user: string; balance: number }>('/api/admin/wallet', { user, amount, reason });
export const adminCodes = () => api<{ code: string; amount: number; note: string; used_at: string | null }[]>('/api/admin/codes');
export const adminMakeCodes = (amount: number, count: number, note: string) =>
	post<{ codes: string[]; amount: number }>('/api/admin/codes', { amount, count, note });
export const adminCardRequests = () =>
	api<{ id: string; created: string; buyer: string; plan: string; amount: number; status: string }[]>('/api/admin/card-requests');
export const adminDecide = (id: string, approve: boolean) => post(`/api/admin/card-requests/${id}`, { approve });
