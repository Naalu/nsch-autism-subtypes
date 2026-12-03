import { loadData, type Context, type Evidence, type Extras, type Model, type Numbers, type Outcomes, type Simulations, type Years } from '#lib/data.ts';
import type { PageLoad } from './$types';

// The small files are read at build time, so the opening and its numbers are in the HTML.
// The map's per-child files are fetched in the browser.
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
