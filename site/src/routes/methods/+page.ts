import { loadData, type Context, type Evidence, type Numbers } from '#lib/data.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => {
	const [numbers, evidence, context] = await Promise.all([
		loadData<Numbers>('numbers.json', fetch),
		loadData<Evidence>('evidence.json', fetch),
		loadData<Context & { funnel: Record<string, number> }>('context.json', fetch)
	]);
	return { numbers, evidence, context };
};
