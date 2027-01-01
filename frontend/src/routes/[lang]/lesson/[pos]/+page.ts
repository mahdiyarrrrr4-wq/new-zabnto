import { error } from '@sveltejs/kit';
import { getLesson, LANG_NAMES, type Lang } from '$lib/api';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ params }) => {
	if (!(params.lang in LANG_NAMES)) error(404, 'زبان پیدا نشد');
	const position = Number(params.pos);
	if (!Number.isInteger(position) || position < 0) error(404, 'درس پیدا نشد');
	try {
		return { lang: params.lang as Lang, lesson: await getLesson(params.lang as Lang, position) };
	} catch {
		error(404, 'درس پیدا نشد');
	}
};
