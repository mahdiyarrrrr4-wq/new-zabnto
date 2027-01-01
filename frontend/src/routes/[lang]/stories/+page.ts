import { error } from '@sveltejs/kit';
import { getStories, LANG_NAMES, LEVELS, type Lang, type Level } from '$lib/api';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ params, url }) => {
	if (!(params.lang in LANG_NAMES)) error(404, 'زبان پیدا نشد');
	const wanted = url.searchParams.get('level') as Level | null;
	const level = wanted && LEVELS.includes(wanted) ? wanted : undefined;
	const stories = await getStories(params.lang as Lang);
	return { lang: params.lang as Lang, level, stories: level ? stories.filter((s) => s.level === level) : stories };
};
