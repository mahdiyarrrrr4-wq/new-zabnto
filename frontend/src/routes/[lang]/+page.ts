import { error } from '@sveltejs/kit';
import { getTopics, type Lang, type Level } from '$lib/api';
import type { PageLoad } from './$types';

const LANGS: Lang[] = ['de', 'en', 'tr', 'fr', 'es', 'ru', 'ar'];
const LEVELS: Level[] = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];

export const load: PageLoad = async ({ params, fetch, url }) => {
	if (!LANGS.includes(params.lang as Lang)) error(404, 'زبان پیدا نشد');

	const lang = params.lang as Lang;
	const wanted = url.searchParams.get('level') as Level | null;
	const level = wanted && LEVELS.includes(wanted) ? wanted : undefined;

	return { lang, level, topics: await getTopics(lang, level, fetch) };
};
