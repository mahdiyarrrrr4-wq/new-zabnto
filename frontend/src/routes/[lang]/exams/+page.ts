import { error } from '@sveltejs/kit';
import { getExams, LANG_NAMES, type Lang } from '$lib/api';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ params }) => {
	if (!(params.lang in LANG_NAMES)) error(404, 'زبان پیدا نشد');
	return { lang: params.lang as Lang, exams: await getExams(params.lang as Lang) };
};
