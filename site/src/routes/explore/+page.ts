import { loadData, type Model, type Numbers } from '#lib/data.ts';
import type { PageLoad } from './$types';

// The model and numbers are read at build time; the per-child files load in the browser.
export const load: PageLoad = async ({ fetch }) => {
	const [model, numbers] = await Promise.all([loadData<Model>('model.json', fetch), loadData<Numbers>('numbers.json', fetch)]);
	return { model, numbers };
};
