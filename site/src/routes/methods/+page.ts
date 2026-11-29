import { loadData, type Context, type Evidence, type Model, type Numbers, type Outcomes, type Years } from '#lib/data.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => {
	const [numbers, evidence, context, model, years, outcomes] = await Promise.all([
		loadData<Numbers>('numbers.json', fetch),
		loadData<Evidence>('evidence.json', fetch),
		loadData<Context & { funnel: Record<string, number> }>('context.json', fetch),
		loadData<Model>('model.json', fetch),
		loadData<Years>('years.json', fetch),
		loadData<Outcomes>('outcomes.json', fetch)
	]);
	return { numbers, evidence, context, model, years, outcomes };
};
