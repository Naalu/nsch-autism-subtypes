/**
 * The shapes of the JSON files in static/data, written by scripts/build_site_data.py,
 * and one loader that respects the GitHub Pages subpath.
 */
import { asset } from '$app/paths';

/** One entry per child, as columns, in a shuffled order. */
export interface Children {
	n: number;
	/** Position on the developmental-language axis, drawn under the model's bell curve. */
	x: number[];
	/** Position on the mental-health axis, drawn under the model's bell curve. */
	y: number[];
	sharp_x: number[];
	sharp_y: number[];
	/** Row in Profiles. */
	profile: number[];
}

/** One entry per distinct set of 18 answers, most common first. */
export interface Profiles {
	/** "0"/"1" per condition, in model order. */
	answers: string[];
	count: number[];
	n_conditions: number[];
	/** Probability of each of the four groups, in site order. */
	class_probabilities: number[][];
	label_by_k: Record<string, number[]>;
	kmeans_label: number[];
	mixture_probability: number[];
}

export interface Condition {
	flag: string;
	label: string;
	prevalence: number;
}

export interface Group {
	name: string;
	short_name: string;
	share_of_children: number;
	weighted_share: number;
	rates: number[];
	center: [number, number];
}

export interface Model {
	conditions: Condition[];
	axes: { x: { name: string; markers: string[] }; y: { name: string; markers: string[] } };
	classes: Group[];
	by_k: { k: number; color_slot: number[]; shares: number[]; centers: [number, number][]; least_stable_jaccard: number | null }[];
}

export type Numbers = Record<string, { value: number; source: string }>;

/** years.json: each survey year's children per group in each map cell, and weighted group shares. */
export interface Years {
	cell: number;
	min_cell: number;
	/** Full group names, in site order; `counts` follow this order. */
	groups: string[];
	maps: { year: number; n: number; cells: { x: number; y: number; counts: number[] }[] }[];
	weighted_shares: { year: number; n: number; class: string; share: number; ci_low: number; ci_high: number }[];
}

/** One replication check on one dataset: agreement (ARI) between two fits. */
export interface CheckResult {
	data: 'real' | 'continuum' | '4 classes';
	replicate: number;
	check: string;
	ari: number;
}

/** The parts of evidence.json the story uses. */
export interface Evidence {
	replication: { real: CheckResult[]; simulated: CheckResult[] };
	shape: { data: 'real' | 'continuum' | 'classes'; replicate: number; improvement: number }[];
	checks_by_k: Record<string, number>[];
	model_comparison: { family: 'latent class' | 'latent trait'; size: number; n_parameters: number; bic: number; at_bound: boolean }[];
	stability: { real: { k: number; min_jaccard: number }[]; simulated?: { data: string; k: number; min_jaccard: number }[] };
	mixture: {
		real: { version: string; groups: number; log_likelihood_gain: number; confidently_placed: number; group_shares: string }[];
		heldout: { split: string; version: string; groups: number; gain_over_one_group: number; gain_se: number }[];
		calibration: { data: 'real' | 'continuum' | '4 classes'; replicate: number; groups: number; log_likelihood_gain: number; confidently_placed: number }[];
	};
}

/** outcomes.json: three outcomes, their rates by group, and prediction on the 2025 survey. */
export interface Outcomes {
	outcomes: Record<
		string,
		{
			description: string;
			overall: { share: number };
			by_class: { class: string; n: number; share: number; low: number; high: number }[];
		}
	>;
	heldout_2025: { outcome: string; model: string; test_log_loss: number; vs_count: number }[];
}

/** clouds.json: 2,500 children from each of three datasets, drawn two ways. */
export interface Cloud {
	x: number[];
	y: number[];
	sharp_x: number[];
	sharp_y: number[];
	gain_over_bell_curve: number;
}
export type Clouds = Record<'real' | 'continuum' | 'classes', Cloud>;

/** The parts of context.json the story uses. */
export interface Context {
	/** How many children each step of the sample selection keeps. */
	funnel: Record<string, number>;
	children_per_year: Record<string, number>;
	/** The story's opening example: one set of answers, how many children share it, and the four-group fit. */
	example: { answers: string; count: number; class_probabilities: number[] };
}

/** The files make site-data writes; SvelteKit checks each against static/data at compile time. */
export interface SortedSet {
	tile: number;
	limit: number;
	n: number;
	/** [column, row, children, most common group] */
	tiles: [number, number, number, number][];
	shares: number[];
}
export interface SpreadPanel {
	/** [across, up, share of children] */
	points: [number, number, number][];
	gain: number;
	densest20: number;
	step: number;
}
export interface DesignShare {
	share: number;
	low: number;
	high: number;
	n: number;
	label?: string;
}
export interface Extras {
	sorted: Record<'real' | 'no_types' | 'four_types', SortedSet>;
	spread: Record<'real' | 'two_scales' | 'four_scales' | 'four_types', SpreadPanel> & {
		spots: { x: number; y: number; share: number; common: string[]; expected_count: number }[];
	};
	lumpiness: { real: number } & Record<string, number[] | number>;
	thresholds: { mark: number; real: boolean; no_types: number; four_types: number }[];
	pass_counts: Record<'no_types' | 'four_types', Record<string, [number, number]>>;
	pass_mark: number;
	outcomes: Record<string, Record<'by_group' | 'by_count' | 'by_developmental' | 'by_mental_health', DesignShare[]>>;
	scales_bic: Record<string, number>;
	/** In how many resamples the followed row of answers was put in each group, in site order, and the group in each resample. */
	followed: { resamples: number; by_group: number[]; sequence: number[] };
	group_ages: { by_group: { mean_age: number; share_12_17: number; share_boys: number }[]; all: { mean_age: number; share_12_17: number; share_boys: number } };
}

/** simulations.json: every simulated set's replication scores, by kind, and lumpiness measured on four scales. */
export interface SimulationKind {
	description: string;
	sets: number;
	/** For each check, every set's agreement in the order the sets were simulated. */
	scores: Record<string, number[]>;
}
export interface Simulations {
	pass_mark: number;
	checks: string[];
	real: Record<string, number>;
	kinds: Record<string, SimulationKind>;
	main: string;
	/** The kind of sets with types the story compares with. */
	types_main: string;
	/** Lumpiness on the two drawn scales for sets from more types, by kind ("6 types", "8 types"). */
	lumpy_types: Record<string, number[]> | null;
	/** Whether those types change with age and survey era, as the no-type sets do. */
	lumpy_matched: boolean;
	/** Lumpiness for no-type sets from four scales changing with age and survey era, the comparison that matches the type sets. */
	lumpy_scales: number[] | null;
	/** Lumpiness for sets drawn from a blurred copy of the real children's four-scale spread: scales with an uneven spread. */
	lumpy_blurred: number[] | null;
	/** Lumpiness for sets from four scales whose spread is a mix of two bells. */
	lumpy_two_bells?: number[] | null;
	/** One typical set's spread map for each matched kind (step 22). */
	spread_matched?: Partial<Record<'four_types' | 'smooth_bell' | 'two_bells', SpreadPanel & { replicate: number }>> | null;
	/** BIC of four scales with a spread of one, two and three bells, keyed by the number of bells. */
	spread_fit?: Record<string, number> | null;
	/** Who the smaller bell of the two-bell model holds. */
	bunch?: { shares: number[]; n_bunch: number; n_children: number; rates_bunch: Record<string, number>; rates_rest: Record<string, number> } | null;
	/** How well each kind of simulated set copies countable facts about the real children (ranges across sets), and label measurements per world. */
	copy: {
		sets: number;
		real: { mean_count: number; none_share: number; distinct_rows: number; followed_count: number };
		kinds: Record<string, { mean_count: number[]; none_share: number[]; distinct_rows: number[]; followed_count: number[]; pair_gap: number }>;
		labels: Record<string, { unsure_share: number; row_top_probability: number; row_stays: number; resamples: number }>;
	} | null;
	direct: { scales: number; real: number; bell: number[]; smooth: number[] } | null;
	/** Every kind fitted within age band and survey era, with counts computed from the full-precision tables. */
	matched: Matched;
	/** 2025 prediction: each model's percent improvement over the count, with 95% intervals from 200 refits (step 23). */
	prediction: { outcome: string; model: string; improvement: number; refit_low: number; refit_high: number; test_low: number; test_high: number }[] | null;
	/** Missed care by number of diagnoses within each group (step 24); share is null where too few children. */
	care_within: { group: string; count: string; share: number | null; low: number | null; high: number | null; n: number }[] | null;
	/** Who the children are, all and by group (step 24). */
	sample: { characteristic: string; level: string; group: string; share: number; low: number; high: number; n: number }[] | null;
}

/** Bunching on one measure for one kind: every survey's score, the range, and how many reach the real children. */
export interface Bunching {
	n: number;
	low: number;
	median: number;
	high: number;
	at_or_above: number;
	values: number[];
}

export interface MatchedKind {
	key: string;
	label: string;
	family: 'groups' | 'scales';
	/** Share of the fitted distance between groups kept (1 for the fitted model); null for kinds without groups. */
	separation: number | null;
	note: string;
	/** Every survey's score on each replication test, by survey. */
	scores: Record<string, number[]> | null;
	surveys: number;
	pass: number;
	pass_strict: number;
	/** 95% interval on the pass share (0 to 1). */
	pass_interval: [number, number];
	each_test: Record<string, number>;
	/** Surveys agreeing more closely than the real children, each test. */
	above_real: Record<string, number>;
	bunching2: Bunching | null;
	bunching4: Bunching | null;
}

export interface Matched {
	pass_mark: number;
	strict_mark: number;
	real: { replication: Record<string, number>; bunching2: number; bunching4: number };
	kinds: MatchedKind[];
	fitted_once: MatchedKind[];
	/** Second round: the stability rule chooses K inside each survey, then the four tests run on four groups. */
	select_k: SelectK[];
	/** Second round: BIC gaps over four scales (positive favors scales), real and in each generator's surveys. */
	fit: FitCalibration | null;
}

export interface SelectK {
	key: string;
	surveys: number;
	/** Surveys whose stability rule chose each K. */
	chose: Record<string, number>;
	chose_four: number;
	/** The real children's result: K = 4 chosen and all four tests passed. */
	chose_four_and_pass: number;
	/** All four tests passed in this rerun (scale models refitted; slightly different surveys). */
	rerun_pass: number;
	interval: [number, number];
}

export interface Gap {
	n: number;
	low: number;
	median: number;
	high: number;
	at_or_above: number;
	/** Every survey's gap. */
	values: number[];
}

export interface FitCalibration {
	real: { four: number; eight: number };
	/** groups, tuned, bell, twobells. */
	generators: Record<string, { four: Gap; eight: Gap }>;
}

export type DataFile =
	| 'simulations.json'
	| 'extras.json'
	| 'children.json'
	| 'profiles.json'
	| 'model.json'
	| 'clouds.json'
	| 'evidence.json'
	| 'outcomes.json'
	| 'years.json'
	| 'context.json'
	| 'numbers.json';

/** Fetch one of the site's data files. */
export async function loadData<T>(name: DataFile, fetcher: typeof fetch = fetch): Promise<T> {
	const response = await fetcher(asset(`data/${name}`));
	if (!response.ok) throw new Error(`Could not load ${name}: the server answered ${response.status}.`);
	return (await response.json()) as T;
}
