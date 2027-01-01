import { error } from '@sveltejs/kit';
import { getStory, LANG_NAMES, type Lang } from '$lib/api';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ params }) => {
	if (!(params.lang in LANG_NAMES)) error(404, 'زبان پیدا نشد');
	try {
		return { lang: params.lang as Lang, story: await getStory(params.id) };
	} catch {
		error(404, 'داستان پیدا نشد');
	}
};
