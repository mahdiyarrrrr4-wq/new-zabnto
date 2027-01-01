import { getLanguages } from '$lib/api';
import type { PageLoad } from './$types';

export const load: PageLoad = async () => ({ languages: await getLanguages() });
