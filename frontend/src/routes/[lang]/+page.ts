import { error } from '@sveltejs/kit';
import { getLanguages, getLessons, getUnits, LANG_NAMES, LEVELS, type Lang, type Level } from '$lib/api';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ params, url }) => {
	if (!(params.lang in LANG_NAMES)) error(404, 'زبان پیدا نشد');
	const lang = params.lang as Lang;
	const wanted = url.searchParams.get('level') as Level | null;
	const level = wanted && LEVELS.includes(wanted) ? wanted : undefined;
	const [units, lessons, languages] = await Promise.all([getUnits(lang), getLessons(lang, level), getLanguages()]);
	return { lang, level, units, lessons, name: languages.find((l) => l.code === lang)?.name ?? LANG_NAMES[lang] };
};
