import { loadData, type Context, type Evidence, type Extras, type Model, type Numbers, type Outcomes, type Simulations, type Years } from '#lib/data.ts';
import type { PageLoad } from './$types';

// The Evidence page reads the same small files as the story, at build time.
export const load: PageLoad = async ({ fetch }) => {
	const [model, numbers, context, years, evidence, outcomes, extras, simulations] = await Promise.all([
		loadData<Model>('model.json', fetch),
		loadData<Numbers>('numbers.json', fetch),
		loadData<Context>('context.json', fetch),
		loadData<Years>('years.json', fetch),
		loadData<Evidence>('evidence.json', fetch),
		loadData<Outcomes>('outcomes.json', fetch),
		loadData<Extras>('extras.json', fetch),
		loadData<Simulations>('simulations.json', fetch)
	]);
	return { model, numbers, context, years, evidence, outcomes, extras, simulations };
};
