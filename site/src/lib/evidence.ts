/**
 * Small pure helpers that turn the evidence files into what the story's figures draw.
 */
import type { CheckResult, Evidence, Matched, MatchedKind, Simulations, Years } from './data.ts';

/** The replication checks the story shows, in order, with plain-language labels. */
export const CHECKS = [
	{ key: 'held-out years', label: 'Fit on 2016 to 2021, compared on 2022 to 2024' },
	{ key: '2025 forward test', label: 'Fit on 2016 to 2024, compared on the 2025 survey' },
	{ key: 'age 6-11 refit', label: 'Fit again on ages 6 to 11 only' },
	{ key: 'age 12-17 refit', label: 'Fit again on ages 12 to 17 only' },
	{ key: 'second method (k-means)', label: 'A different method (k-means) on the same children' }
] as const;

export interface CheckRow {
	key: string;
	label: string;
	real: number;
	noGroups: number[];
	fourGroups: number[];
	/** Sets from eight overlapping types, when that run is in. */
	eight?: number[];
}

/** One row per check: the real agreement and each simulated replicate's, sorted. */
export function checkRows(replication: Evidence['replication']): CheckRow[] {
	const of = (data: CheckResult['data'], key: string) =>
		replication.simulated
			.filter((r) => r.data === data && r.check === key)
			.map((r) => r.ari)
			.sort((a, b) => a - b);
	return CHECKS.map(({ key, label }) => {
		const real = replication.real.find((r) => r.check === key);
		if (!real) throw new Error(`evidence.json has no real result for "${key}"`);
		return { key, label, real: real.ari, noGroups: of('continuum', key), fourGroups: of('4 classes', key) };
	});
}

/** Chart rows for the four replication checks: the real value, one kind of no-type set and the four-type sets. */
export function simulationRows(sim: Simulations, kind: string = sim.main): CheckRow[] {
	return sim.checks.map((key) => ({
		key,
		label: CHECKS.find((c) => c.key === key)?.label ?? key,
		real: sim.real[key],
		noGroups: [...sim.kinds[kind].scores[key]].sort((a, b) => a - b),
		fourGroups: [...sim.kinds[sim.types_main].scores[key]].sort((a, b) => a - b),
		eight: sim.kinds.eight_types_age_year ? [...sim.kinds.eight_types_age_year.scores[key]].sort((a, b) => a - b) : undefined
	}));
}

/** For each set of a kind, its lowest agreement across the checks: the set passes every check when this reaches the mark. */
export function lowestBySet(sim: Simulations, kind: string): number[] {
	const scores = sim.kinds[kind].scores;
	return scores[sim.checks[0]].map((_, i) => Math.min(...sim.checks.map((c) => scores[c][i])));
}

/** How many sets of a kind score below the real children on each check. */
export function realBeats(sim: Simulations, kind: string): Record<string, number> {
	return Object.fromEntries(sim.checks.map((c) => [c, sim.kinds[kind].scores[c].filter((v) => v < sim.real[c]).length]));
}

/**
 * A value and a range in words, with enough decimals that a value outside the range never
 * reads as equal to its end ("0.541 against 0.442 to 0.540", not "0.54 against 0.44 to 0.54").
 */
export function againstRange(value: number, simulated: number[]): string {
	const low = Math.min(...simulated);
	const high = Math.max(...simulated);
	let digits = 2;
	while (digits < 4 && (value.toFixed(digits) === low.toFixed(digits) || value.toFixed(digits) === high.toFixed(digits))) digits++;
	return `${value.toFixed(digits)} against ${low.toFixed(digits)} to ${high.toFixed(digits)}`;
}

/**
 * Where the real value falls against a set of simulated values. A value within `tolerance`
 * of an end counts as inside: agreement differences that small are noise, and calling
 * 0.5411 "above" 0.5408 would overstate them.
 */
export function position(value: number, simulated: number[], tolerance = 0.005): 'below' | 'within' | 'above' {
	if (value < Math.min(...simulated) - tolerance) return 'below';
	if (value > Math.max(...simulated) + tolerance) return 'above';
	return 'within';
}

/** The most common group in a map cell, and its share of the cell. */
export function dominant(counts: number[]): { group: number; share: number; total: number } {
	let group = 0;
	let total = 0;
	for (let g = 0; g < counts.length; g++) {
		total += counts[g];
		if (counts[g] > counts[group]) group = g;
	}
	return { group, share: total ? counts[group] / total : 0, total };
}

/** Weighted shares by year as one series per group, in site order. */
export function sharesByGroup(years: Years, groupNames: string[]) {
	return groupNames.map((name) =>
		years.weighted_shares
			.filter((row) => row.class === name)
			.sort((a, b) => a.year - b.year)
			.map((row) => ({ year: row.year, share: row.share, low: row.ci_low, high: row.ci_high }))
	);
}

/** The shape check as one strip row: how much better a lumpy distribution fits than a bell curve. */
export function shapeRow(shape: Evidence['shape']): CheckRow {
	const of = (data: string) => shape.filter((s) => s.data === data).map((s) => s.improvement).sort((a, b) => a - b);
	const real = of('real')[0];
	if (real === undefined) throw new Error('evidence.json has no shape check for the real children');
	return { key: 'shape', label: 'How much better a lumpy distribution fits than a bell curve', real, noGroups: of('continuum'), fourGroups: of('classes') };
}

/** Smallest and largest of the shape check's improvement over a bell curve, per dataset. */
export function shapeRanges(shape: Evidence['shape']) {
	const range = (data: string) => {
		const values = shape.filter((s) => s.data === data).map((s) => s.improvement);
		return { min: Math.min(...values), max: Math.max(...values) };
	};
	return { real: range('real').min, continuum: range('continuum'), classes: range('classes') };
}

/** The mixture check as two strip rows: fit gain from a second group, and the share confidently placed. */
export function mixtureRows(mixture: Evidence['mixture']): { gain: CheckRow; placed: CheckRow } {
	const real = mixture.real.find((r) => r.version === 'shared spread' && r.groups === 2);
	if (!real) throw new Error('evidence.json has no two-group shared-spread mixture fit');
	const sims = (data: CheckResult['data'], field: 'log_likelihood_gain' | 'confidently_placed') =>
		mixture.calibration
			.filter((r) => r.data === data && r.groups === 2)
			.map((r) => r[field])
			.sort((a, b) => a - b);
	return {
		gain: {
			key: 'gain',
			label: 'How much a second group on top of the two scales improves the fit',
			real: real.log_likelihood_gain,
			noGroups: sims('continuum', 'log_likelihood_gain'),
			fourGroups: sims('4 classes', 'log_likelihood_gain')
		},
		placed: {
			key: 'placed',
			label: 'Share of children placed in one of the two groups with 80% probability or more',
			real: real.confidently_placed,
			noGroups: sims('continuum', 'confidently_placed'),
			fourGroups: sims('4 classes', 'confidently_placed')
		}
	};
}

/** The models compared in the outcome check, in the order the table shows them, with plain names. */
export const PREDICTORS = [
	{ model: 'class', label: 'The group label alone' },
	{ model: 'factor scores', label: 'The two scale scores' },
	{ model: 'factor scores + class', label: 'The two scores and the group label' },
	{ model: 'all 18 flags', label: 'All 18 answers' }
] as const;

/** Percent improvement over counting diagnoses, per outcome and predictor; negative is worse than the count. */
export function improvementOverCount(heldout: { outcome: string; model: string; test_log_loss: number; vs_count: number }[], outcome: string) {
	const base = heldout.find((r) => r.outcome === outcome && r.model === 'count');
	if (!base) throw new Error(`no counting baseline for ${outcome}`);
	return PREDICTORS.map(({ model, label }) => {
		const row = heldout.find((r) => r.outcome === outcome && r.model === model);
		return { model, label, percent: row ? (-100 * row.vs_count) / base.test_log_loss : NaN };
	});
}

/** A matched kind by key; throws when the data file lacks it, so a missing run fails the build instead of showing a gap. */
export function kindOf(matched: Matched, key: string): MatchedKind {
	const found = matched.kinds.find((k) => k.key === key) ?? matched.fitted_once.find((k) => k.key === key);
	if (!found) throw new Error(`simulations.json has no matched kind "${key}"`);
	return found;
}

/** For each survey of a kind, its lowest score across the four replication tests. */
export function lowestOf(kind: MatchedKind): number[] {
	const scores = kind.scores!;
	const checks = Object.keys(scores);
	return scores[checks[0]].map((_, i) => Math.min(...checks.map((c) => scores[c][i])));
}

/** Chart rows for the replication tests: the real score and three matched kinds' scores, sorted. */
export function matchedRows(matched: Matched, keys: { circles: string; squares: string; open?: string }): CheckRow[] {
	const sorted = (key: string, check: string) => [...kindOf(matched, key).scores![check]].sort((a, b) => a - b);
	return Object.keys(matched.real.replication).map((check) => ({
		key: check,
		label: CHECKS.find((c) => c.key === check)?.label ?? check,
		real: matched.real.replication[check],
		noGroups: sorted(keys.circles, check),
		fourGroups: sorted(keys.squares, check),
		eight: keys.open ? sorted(keys.open, check) : undefined
	}));
}

/**
 * The one match rule, shared with `matched_kinds.verdict` in Python: a kind matches on a bunching
 * measure when at least one survey in ten scores at or above the real children and at least one
 * in ten below them. Set after the first results; every table shows the counts it is applied to.
 */
export type Verdict = 'matches' | 'too bunched' | 'too smooth';
export function verdictOf(b: { at_or_above: number; n: number }): Verdict {
	if (b.at_or_above < 0.1 * b.n) return 'too smooth';
	if (b.n - b.at_or_above < 0.1 * b.n) return 'too bunched';
	return 'matches';
}
