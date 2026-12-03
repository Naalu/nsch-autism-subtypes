/**
 * Placing a set of answers in the four-group model, and scoring two cuts on the map
 * against the four groups. Both run in the browser on the published model and data.
 */
import type { Children, Model, Profiles } from './data.ts';
import { mostLikely } from './describe.ts';

/**
 * The four-group model's probabilities for one set of 18 answers (1 = yes): each group's
 * share times the chance of these answers given that group's diagnosis rates, normalized.
 * Computed in logs, so long lists of answers do not underflow.
 */
export function placeAnswers(answers: number[], model: Model): number[] {
	const logs = model.classes.map((group) => {
		let log = Math.log(group.share_of_children);
		answers.forEach((yes, j) => {
			const rate = Math.min(Math.max(group.rates[j], 1e-9), 1 - 1e-9);
			log += yes ? Math.log(rate) : Math.log(1 - rate);
		});
		return log;
	});
	const top = Math.max(...logs);
	const weights = logs.map((l) => Math.exp(l - top));
	const total = weights.reduce((a, b) => a + b, 0);
	return weights.map((w) => w / total);
}

/** The quadrant each cut puts a child in, numbered like the four groups: low/low, high across, high up, both. */
export function quadrant(x: number, y: number, across: number, up: number): number {
	return (x >= across ? 1 : 0) + (y >= up ? 2 : 0);
}

/** Share of children whose quadrant is their best-fitting group. */
export function cutAgreement(children: Children, bestGroup: Uint8Array, across: number, up: number): number {
	let same = 0;
	for (let i = 0; i < children.n; i++) if (quadrant(children.x[i], children.y[i], across, up) === bestGroup[i]) same++;
	return same / children.n;
}

/** Each child's best-fitting group, as a compact array. */
export function bestGroups(children: Children, profiles: Profiles): Uint8Array {
	const out = new Uint8Array(children.n);
	for (let i = 0; i < children.n; i++) out[i] = mostLikely(children.profile[i], profiles).group;
	return out;
}

/** The pair of cuts on a grid that agrees best with the groups. */
export function bestCuts(children: Children, bestGroup: Uint8Array, limit = 2, step = 0.1): { across: number; up: number; agreement: number } {
	let best = { across: 0, up: 0, agreement: -1 };
	for (let a = -limit; a <= limit + 1e-9; a += step) {
		for (let u = -limit; u <= limit + 1e-9; u += step) {
			const agreement = cutAgreement(children, bestGroup, a, u);
			if (agreement > best.agreement) best = { across: Math.round(a * 10) / 10, up: Math.round(u * 10) / 10, agreement };
		}
	}
	return best;
}
