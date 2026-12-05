<script lang="ts">
	import BunchingStrips from '#lib/components/BunchingStrips.svelte';
	import Checklist from '#lib/components/Checklist.svelte';
	import ChecksChart from '#lib/components/ChecksChart.svelte';
	import FitBars from '#lib/components/FitBars.svelte';
	import GainBars from '#lib/components/GainBars.svelte';
	import KindStrip from '#lib/components/KindStrip.svelte';
	import OutcomePanels from '#lib/components/OutcomePanels.svelte';
	import ReplicationStrip from '#lib/components/ReplicationStrip.svelte';
	import SeparationPath from '#lib/components/SeparationPath.svelte';
	import type { Bunching, MatchedKind } from '#lib/data.ts';
	import { kindOf, lowestOf, matchedRows, mixtureRows, verdictOf } from '#lib/evidence.ts';
	import { percent, WORLD } from '#lib/groups.ts';
	import { resolve } from '$app/paths';

	let { data } = $props();

	const REPO = 'https://github.com/Naalu/nsch-autism-subtypes';
	const sim = $derived(data.simulations);
	const extras = $derived(data.extras);
	const matched = $derived(sim.matched);
	const MARK = $derived(matched.pass_mark);
	const STRICT = $derived(matched.strict_mark);
	const v = (key: string) => data.numbers[key].value;
	const count = (x: number) => Math.round(x).toLocaleString('en-US');
	const CHECK_NAMES: Record<string, string> = {
		'held-out years': 'Years',
		'2025 forward test': '2025',
		'age 6-11 refit': 'Ages 6-11',
		'age 12-17 refit': 'Ages 12-17'
	};
	const checks = $derived(Object.keys(matched.real.replication));

	// Replication: the reader picks which kind with no groups to set beside the four groups as fitted and 10% closer.
	const noGroupKinds = $derived(matched.kinds.filter((k) => k.family === 'scales' && k.scores));
	let picked = $state<string | null>(null);
	const pickedKey = $derived(picked ?? 'two_bells');
	const pickedKind = $derived(kindOf(matched, pickedKey));
	const rows = $derived(matchedRows(matched, { circles: pickedKey, squares: 'four_groups', open: 'sep_0_9' }));
	const lowest = $derived({ none: lowestOf(pickedKind), types: lowestOf(kindOf(matched, 'four_groups')), eight: lowestOf(kindOf(matched, 'sep_0_9')) });
	const names = $derived({
		none: `with no groups (${pickedKind.label.replace('No groups: ', '')})`,
		types: 'with four groups as fitted',
		eight: 'with four groups 10% closer'
	});
	const interval = (k: MatchedKind) => `${Math.round(100 * k.pass_interval[0])} to ${Math.round(100 * k.pass_interval[1])}`;

	// Bunching on two scales, every matched kind, for the strip.
	const strip = $derived(
		matched.kinds
			.filter((k) => k.bunching2 && (k.separation === null || k.separation === 1 || k.separation === 0.9))
			.map((k) => ({ label: k.label, values: k.bunching2!.values, color: k.family === 'groups' ? WORLD.types : WORLD.scales, square: k.family === 'groups' }))
	);
	const range = (b: Bunching | null) => (b ? `${Math.round(b.low)} to ${Math.round(b.high)}` : 'not run');
	const reach = (b: Bunching | null) => (b ? `${b.at_or_above} of ${b.n}` : '');
	const where = (b: Bunching | null) => {
		if (!b) return '';
		const v = verdictOf(b);
		return v === 'matches' ? 'Matches' : v === 'too bunched' ? 'Too bunched' : 'Too smooth';
	};
	const mixture = $derived(mixtureRows(data.evidence.mixture));

	// Outcomes predicted for 2025, with 95% intervals from 200 refits (step 23).
	const pred = (outcome: string, model: string) => sim.prediction?.find((r) => r.outcome === outcome && r.model === model);
	const BAR_MODELS = [
		{ model: 'class', name: 'Group label' },
		{ model: 'both', name: 'Count and group label' },
		{ model: 'factor scores', name: 'Two scale positions' },
		{ model: 'all 18 flags', name: 'All 18 answers' }
	];
	const gainRows = $derived(
		[
			{ label: 'Parent chose "severe" for the child\'s autism', key: 'severity' },
			{ label: 'Needed health care and did not get it', key: 'forgone_care' },
			{ label: 'Visited an emergency room in the past year', key: 'er_visits' }
		].map((r) => ({
			label: r.label,
			bars: BAR_MODELS.map(({ model, name }) => {
				const found = pred(r.key, model)!;
				return { name, value: found.improvement, low: found.refit_low, high: found.refit_high };
			})
		}))
	);
	const PREDICTORS: [string, string][] = [
		['class', 'Group label'],
		['class probabilities', 'Group probabilities'],
		['both', 'Count and group label'],
		['count + class probabilities', 'Count and group probabilities'],
		['factor scores', 'Two scale positions'],
		['factor scores + class', 'Two scale positions and group label'],
		['all 18 flags', 'All 18 diagnoses']
	];
	const OUTCOME_KEYS = ['severity', 'forgone_care', 'er_visits'];
	const signed = (x: number) => `${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.abs(x).toFixed(1)}`;
	const GROUP_ORDER = ['Fewer reported diagnoses', 'Developmental and language', 'Mental health and behavior', 'Both kinds'];
	const COUNT_BANDS = ['0 or 1', '2 or 3', '4 or 5', '6 or more'];
	const careCell = (group: string, band: string) => sim.care_within?.find((r) => r.group === group && r.count === band);
	const SAMPLE_GROUPS = ['All children', ...GROUP_ORDER];
	const sampleChars = $derived([...new Set((sim.sample ?? []).map((r) => r.characteristic))]);
	const sampleLevels = (c: string) => [...new Set((sim.sample ?? []).filter((r) => r.characteristic === c).map((r) => r.level))];
	// A share above zero that rounds to 0 prints as "<1" so a rare category does not read as empty.
	const samplePct = (share: number | undefined) => (share && share < 0.005 ? '<1' : String(Math.round(100 * (share ?? 0))));
	const sampleCell = (c: string, level: string, group: string) => sim.sample?.find((r) => r.characteristic === c && r.level === level && r.group === group);

	const copy = $derived(sim.copy);
	const storyKept = $derived(Math.max(...extras.followed.by_group));
	const span = (xs: number[], digits = 0) => (xs[0] === xs[1] ? xs[0].toFixed(digits) : `${xs[0].toFixed(digits)} to ${xs[1].toFixed(digits)}`);
	const COPY_ROWS = [
		{ key: 'mean_count', label: 'Diagnoses per child, on average', digits: 2, pct: false },
		{ key: 'none_share', label: 'Share with none of the 18', digits: 1, pct: true },
		{ key: 'distinct_rows', label: 'Distinct rows of answers', digits: 0, pct: false },
		{ key: 'followed_count', label: 'Children with exactly ADHD and anxiety', digits: 0, pct: false }
	] as const;
	const bic = $derived(extras.scales_bic);
	const bestClassBic = $derived(Math.min(...data.evidence.model_comparison.filter((m) => m.family === 'latent class').map((m) => m.bic)));
	// Second round: K chosen inside each survey, and the fit score under known truth.
	const SELECT_NAMES: Record<string, string> = {
		four_groups: 'Four groups as fitted',
		sep_0_9: 'Four groups 10% closer',
		two_bells: 'No groups: two bells',
		smooth_bell: 'No groups: smooth bell',
		three_scales: 'No groups: three scales',
		blurred_copy: 'No groups: blurred copy'
	};
	const chosen = (c: Record<string, number>) =>
		Object.entries(c)
			.map(([k, n]) => `${k}: ${n}`)
			.join(', ');
	const FIT_NAMES: Record<string, string> = {
		groups: 'Four groups as fitted',
		tuned: 'Four groups 10% closer',
		eight: 'Eight groups as fitted',
		bell: 'No groups: smooth bell',
		twobells: 'No groups: two bells'
	};
	const whole = (x: number) => `${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.abs(Math.round(x)).toLocaleString('en-US')}`;
	const fitCal = $derived(matched.fit);
	// Every kind's bunching on both measures, groups from most bunched to least, then the kinds without groups.
	const STRIP_ROWS = [
		{ key: 'four_groups', name: 'Four groups as fitted' },
		{ key: 'sep_0_9', name: 'Four groups 10% closer', note: 'distance chosen to match on two scales' },
		{ key: 'eight_groups', name: 'Eight groups' },
		{ key: 'six_groups', name: 'Six groups' },
		{ key: 'gap_1_4', name: 'No groups: two bells 40% further apart', note: 'distance chosen to match on both' },
		{ key: 'blurred_copy', name: 'No groups: blurred copy', note: "the real children's own spread, blurred" },
		{ key: 'two_bells', name: 'No groups: two bells', note: 'four scales; a small second bell' },
		{ key: 'smooth_bell', name: 'No groups: smooth bell', note: 'four scales' },
		{ key: 'three_scales', name: 'No groups: three scales', note: 'one smooth bell' }
	];
	const paramsOf = (family: string, size: number) => data.evidence.model_comparison.find((m) => m.family === family && m.size === size)?.n_parameters ?? 0;
	const fewerParams = $derived(paramsOf('latent class', 8) - paramsOf('latent trait', 4));
	const bellsApart = $derived(kindOf(matched, 'gap_1_4'));
	const younger = $derived(matched.kinds.filter((k) => k.scores).map((k) => k.above_real['age 6-11 refit']));
</script>

<svelte:head>
	<title>Evidence: Subtypes or scales?</title>
</svelte:head>

<article class="wide">
	<header class="intro">
		<h1>Evidence</h1>
		<p class="prose">
			Each claim on the <a href={resolve('/')}>story</a>, with the full figure, how it was computed, what would overturn it, and the
			work it builds on. Definitions are in the <a href="{resolve('methods/')}#glossary">glossary</a>; the
			<a href="{REPO}/tree/main/paper">paper</a> has the complete account.
		</p>
		<nav aria-label="On this page" class="toc">
			<a href="#sample">Who the children are</a>
			<a href="#simulations">The simulated surveys</a>
			<a href="#replication">Replication</a>
			<a href="#choose-k">Choosing the number</a>
			<a href="#checklist">The checklist</a>
			<a href="#bunching">Bunching</a>
			<a href="#fit">Fit</a>
			<a href="#verdict">The verdict</a>
			<a href="#outcomes">Outcomes</a>
			<a href="#literature">Related work</a>
			<a href="#recipe">The recipe</a>
			<a href="#limits">Limits</a>
		</nav>
	</header>

	<section aria-labelledby="sample">
		<h2 id="sample">Who the children are</h2>
		<p class="prose">
			{count(v('children'))} autistic children aged 6 to 17 in the 2016 to 2024 surveys, with all 18 answers; {count(v('children_2025'))}
			more in 2025, set aside for the last test. What was sorted is the list of other diagnoses a parent reports for the child. Race and ethnicity,
			insurance and household income below were read from the Census files for these children only, to describe them; they never
			enter a model. Shares use the survey's weights.
		</p>
		{#if sim.sample}
			<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
			<div class="table-wrap" role="region" aria-label="Who the children are, by group; scrolls sideways on small screens" tabindex="0">
				<table>
					<caption>Weighted share (%) of all children and of each group</caption>
					<thead>
						<tr><th scope="col">Characteristic</th>{#each SAMPLE_GROUPS as g}<th scope="col">{g}</th>{/each}</tr>
					</thead>
					<tbody>
						{#each sampleChars as c}
							<tr><th scope="rowgroup" colspan={SAMPLE_GROUPS.length + 1} class="subhead">{c}</th></tr>
							{#each sampleLevels(c) as level}
								<tr>
									<th scope="row">{level}</th>
									{#each SAMPLE_GROUPS as g}<td class="num">{samplePct(sampleCell(c, level, g)?.share)}</td>{/each}
								</tr>
							{/each}
						{/each}
					</tbody>
				</table>
			</div>
			<p class="note">Household income is the family's income as a share of the federal poverty line, averaged over the Census Bureau's imputations.</p>
		{/if}
	</section>

	<section aria-labelledby="simulations">
		<h2 id="simulations">The simulated surveys</h2>
		<p class="prose">
			A pass on a validity test means something only if data without groups would fail it. Following Hennig and Lin (2015), we
			simulate data from fitted models and run every test on them exactly as on the real data. Each simulated survey has one row per
			real child and keeps that child's age band and survey year, and every model is fitted separately within each age band (6 to
			11, 12 to 17) and survey era (2016 to 2021, 2022 on), so answers change with age and era as the real ones do. Seeds are fixed
			in the scripts.
		</p>
		<ul class="prose">
			<li><strong>Four groups as fitted</strong>: our four-group latent class model treated as true. Children in a group share its rate of each diagnosis.</li>
			<li>
				<strong>Four groups pulled closer</strong>: the same model with every group's rates moved toward the overall rates, keeping a
				share s of the fitted distance (s = 0.6, 0.7, 0.8, 0.85, 0.9, 0.925, 0.95). Group sizes and each diagnosis's overall rate stay
				as fitted, and every s uses the same random draws. s = 0.9 is "10% closer".
			</li>
			<li><strong>Six groups</strong> and <strong>eight groups</strong>: latent class models with six and eight groups. Eight is the number the fit score prefers among group models.</li>
			<li><strong>No groups: smooth bell</strong>: a four-scale latent trait model with a normal spread of positions. <strong>Three scales</strong>: the same with three.</li>
			<li>
				<strong>No groups: two bells</strong>: four scales whose spread is a mix of two normals, the best-fitting model of all. A mix of
				two normals is a two-part model, but children differ only by position on the scales, so we count it with the scale models.
			</li>
			<li>
				<strong>No groups: blurred copy</strong>: four scales with the real children's own spread, estimated with no assumed shape and
				then blurred. It inherits whatever lumps the real spread has.
			</li>
		</ul>
		<p class="prose">
			Chosen after seeing the first results: the rule that picked four groups (the planned fit score picked eight), k-means in place of hierarchical clustering, every scale model and simulated check, the separation sweep, the two-bell and blurred-copy models, the four-scale bunching
			measure, and the stricter pass mark. The same models fitted once to all children are reported below as a sensitivity check.
			Every count on this site is computed once from the full-precision tables (<code>nsch_subtypes/matched_kinds.py</code>), the same
			code the paper's tables use.
		</p>
		{#if copy}
			<p class="prose">
				How fair a copy are the simulated surveys? Below, things anyone can count, in the real children and across {copy.sets} earlier
				surveys of two kinds fitted to all children at once. The surveys with no groups match the real children about as well as
				surveys built from four groups, and match how diagnoses go together in pairs slightly better (mean gap in pair rates
				{copy.kinds.no_types.pair_gap.toFixed(4)}, against {copy.kinds.four_types.pair_gap.toFixed(4)}).
			</p>
			<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
			<div class="table-wrap" role="region" aria-label="How well simulated surveys copy countable facts; scrolls sideways on small screens" tabindex="0">
				<table>
					<caption>Countable facts, real children against the range across {copy.sets} simulated surveys</caption>
					<thead>
						<tr><th scope="col">Fact</th><th scope="col">Real children</th><th scope="col">No groups</th><th scope="col">Four groups</th></tr>
					</thead>
					<tbody>
						{#each COPY_ROWS as r}
							{@const f = (x: number) => (r.pct ? 100 * x : x)}
							<tr>
								<th scope="row">{r.label}</th>
								<td class="num">{f(copy.real[r.key]).toFixed(r.digits)}{r.pct ? '%' : ''}</td>
								<td class="num">{span(copy.kinds.no_types[r.key].map(f), r.digits)}{r.pct ? '%' : ''}</td>
								<td class="num">{span(copy.kinds.four_types[r.key].map(f), r.digits)}{r.pct ? '%' : ''}</td>
							</tr>
						{/each}
						<tr>
							<th scope="row">Re-runs in which ADHD and anxiety keep their usual group</th>
							<td class="num">{storyKept} of {extras.followed.resamples}*</td>
							<td class="num">{copy.labels.no_types.row_stays} of {copy.labels.no_types.resamples}</td>
							<td class="num">{copy.labels.four_types.row_stays} of {copy.labels.four_types.resamples}</td>
						</tr>
						<tr>
							<th scope="row">Children the four-group sorting is less than 80% sure about</th>
							<td class="num">{percent(copy.labels.real.unsure_share)}</td>
							<td class="num">{percent(copy.labels.no_types.unsure_share)}</td>
							<td class="num">{percent(copy.labels.four_types.unsure_share)}</td>
						</tr>
					</tbody>
				</table>
			</div>
			<p class="note">
				*From the story's replay; a second run on the real children with different random draws gave {copy.labels.real.row_stays} of
				{copy.labels.real.resamples}. The last two rows are from one survey of each kind. Labels change near borders in every kind of
				survey, so neither row tells groups from scales.
			</p>
		{/if}
	</section>

	<section aria-labelledby="replication">
		<h2 id="replication">Replication</h2>
		<p class="prose">
			Four tests, each the adjusted Rand index between two four-group sortings of the same children: groups built on 2016 to 2021
			against groups built on 2022 to 2024, labeling the 2022 to 2024 children; the frozen 2016 to 2024 groups against a fresh fit on
			the 2025 survey; and the children aged 6 to 11, then 12 to 17, sorted on their own against the groups built on everyone. The
			pass mark of {MARK} was fixed before any model was fit. It is the lower bound of "moderate" agreement in Steinley's (2004)
			heuristics, which were derived for agreement with a known true partition; we apply them to agreement between two fitted
			partitions. The first two tests are replication in the strict sense. The age tests are consistency checks: the groups built on
			everyone include the children being tested, which makes them easier to pass.
		</p>
		<div class="kind-pick" role="group" aria-label="Which simulated surveys with no groups to show">
			<span>Surveys with no groups:</span>
			{#each noGroupKinds as k}
				<button type="button" aria-pressed={pickedKey === k.key} onclick={() => (picked = k.key)}>{k.label.replace('No groups: ', '')}</button>
			{/each}
		</div>
		<ChecksChart {rows} {lowest} fixed={MARK} {names} third="square" />
		<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
		<div class="table-wrap" role="region" aria-label="Pass counts by kind of simulated survey; scrolls sideways on small screens" tabindex="0">
			<table>
				<caption
					>Surveys (of 100) passing each test at {MARK}, with how many agree more closely than the real children in brackets; then all
					four, its 95% interval, and all four at the stricter mark {STRICT}</caption
				>
				<thead>
					<tr>
						<th scope="col">Kind</th>
						{#each checks as c}<th scope="col">{CHECK_NAMES[c]}</th>{/each}
						<th scope="col">All four</th>
						<th scope="col">95% interval</th>
						<th scope="col">At {STRICT}</th>
					</tr>
				</thead>
				<tbody>
					<tr>
						<th scope="row">Real children (score)</th>
						{#each checks as c}<td class="num">{matched.real.replication[c].toFixed(3)}</td>{/each}
						<td class="num">pass</td>
						<td></td>
						<td class="num">fail</td>
					</tr>
					{#each matched.kinds.filter((k) => k.scores) as k (k.key)}
						<tr>
							<th scope="row">{k.label}</th>
							{#each checks as c}<td class="num">{k.each_test[c]} <span class="beats">({k.above_real[c]})</span></td>{/each}
							<td class="num">{k.pass}</td>
							<td class="num">{interval(k)}</td>
							<td class="num">{k.pass_strict}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<p class="prose">
			A pass does not need groups: {matched.kinds
				.filter((k) => k.family === 'scales' && k.scores)
				.map((k) => k.pass)
				.join(', ')} of 100 surveys with no groups pass. The pass rate follows how far apart the groups are, from 0 at s = 0.6 to
			{kindOf(matched, 'four_groups').pass} as fitted, so it rules out heavy overlap and makes six groups unlikely, but cannot tell
			groups that overlap a little from no groups. On the ages 6 to 11 test the real children sit low against most kinds
			({Math.min(...younger)} to {Math.max(...younger)} of 100 surveys agree more closely): none of these models captures how the two age
			bands differ. What would overturn the claim: realistic simulated surveys with no groups failing these tests at the rate the real
			children pass them.
		</p>
		<h3 id="choose-k">Choosing the number of groups inside each survey</h3>
		<p class="prose">
			The tests above sort every survey into four groups, but a real study chooses how many to keep. In a second round we ran the whole
			pipeline in 100 surveys of each kind: the stability rule chose the number (the largest at which every group keeps a mean
			bootstrap Jaccard of at least 0.75, trying 2 upward, stopping after two failures in a row or at 8, with 50 resamples of 5 starts
			each), and the four tests ran on four groups. A survey ends as the real children did when the rule chose four and all four tests
			passed. For this round the cell models were refitted on other hardware; the group models gave the same surveys, and the scale
			models slightly different ones, so the last column sets this run's pass count beside the first.
		</p>
		<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
		<div class="table-wrap" role="region" aria-label="Choosing the number of groups; scrolls sideways on small screens" tabindex="0">
			<table>
				<caption>Surveys (of 100) by the number of groups the stability rule chose, and how many ended as the real children did</caption>
				<thead>
					<tr>
						<th scope="col">Kind</th><th scope="col">Number chosen: surveys</th><th scope="col">Chose four</th><th scope="col"
							>Four and all pass</th
						><th scope="col">95% interval</th><th scope="col">All pass, this run (first run)</th>
					</tr>
				</thead>
				<tbody>
					<tr>
						<th scope="row">Real children</th>
						<td class="num">4</td><td class="num">yes</td><td class="num">yes</td><td></td><td class="num">pass</td>
					</tr>
					{#each matched.select_k as r (r.key)}
						<tr>
							<th scope="row">{SELECT_NAMES[r.key] ?? r.key}</th>
							<td class="num">{chosen(r.chose)}</td>
							<td class="num">{r.chose_four}</td>
							<td class="num">{r.chose_four_and_pass}</td>
							<td class="num">{Math.round(100 * r.interval[0])} to {Math.round(100 * r.interval[1])}</td>
							<td class="num">{r.rerun_pass} ({kindOf(matched, r.key).pass})</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<p class="prose">
			Choosing the number separates the kinds more than the four tests alone: surveys with groups choose four every time, and surveys
			without groups more often choose five or six. It does not settle the question, since the real result (four stable groups that
			pass) still came from up to {Math.max(...matched.select_k.filter((r) => !['four_groups', 'sep_0_9'].includes(r.key)).map((r) => r.chose_four_and_pass))}
			of 100 surveys without groups. Code: <code>scripts/15_replication_calibration.py --select-k</code>.
		</p>
		<h3 id="once">Sensitivity: models fitted once to all children</h3>
		<p class="prose">
			Fitted once to everyone instead of by age band and era, the simulated surveys are more uniform and pass more often. These were
			our first runs; the matched versions above are the like-for-like comparison.
		</p>
		<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
		<div class="table-wrap" role="region" aria-label="Models fitted once; scrolls sideways on small screens" tabindex="0">
			<table>
				<caption>Fitted once against fitted by age band and era: surveys (of 100) passing all four tests</caption>
				<thead><tr><th scope="col">Kind</th><th scope="col">Fitted once</th><th scope="col">At {STRICT}</th><th scope="col">Bunching, fitted once</th></tr></thead>
				<tbody>
					{#each matched.fitted_once as k (k.key)}
						<tr>
							<th scope="row">{k.label.replace(', fitted once', '')}</th>
							<td class="num">{k.pass}</td>
							<td class="num">{k.pass_strict}</td>
							<td>{k.bunching2 ? `two scales ${range(k.bunching2)} (${reach(k.bunching2)} at or above)` : k.bunching4 ? `four scales ${range(k.bunching4)} (${reach(k.bunching4)} at or above)` : 'not run'}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	</section>

	<section aria-labelledby="checklist">
		<h2 id="checklist">The rest of the checklist</h2>
		<p class="prose">
			Agelink van Rentergem and colleagues (2021) reviewed 156 autism subtyping studies and grouped the ways they validate subtypes
			into seven strategies. They present the list as considerations, not a quality score. Our groups on each, with how often the
			reviewed studies used it:
		</p>
		<Checklist numbers={data.numbers} />
		<p class="note">
			The second method (k-means) disagrees with the four groups ({v('ari_kmeans').toFixed(2)}), and surveys built from four real
			groups disagree about as much, so it does not separate the two. Resampling stability (least stable group, mean Jaccard
			{v('least_stable_jaccard_k4').toFixed(2)}, against Hennig's 0.75) was also passed by a survey with no groups. The checks on
			outcomes and on diagnoses ever given could not be simulated.
		</p>
	</section>

	<section aria-labelledby="bunching">
		<h2 id="bunching">Bunching</h2>
		<p class="prose">
			If the diagnoses fall into groups, children's positions on the scales cluster at a few places. For every survey we refit the scale model,
			estimate the spread of positions with no assumed shape (a nonparametric maximum likelihood estimate of the latent distribution
			on a grid, with the item parameters held as fitted), and record how much that estimate improves the log-likelihood over a
			normal. We call this the bunching score and compute it on two scales (a 41 by 41 grid) and on four (11 points a side). Markon
			and Krueger (2006) proposed a related way to tell discrete from continuous latent variables. The estimate is lumpy even for
			smooth data, and always comes out as a few points (Lindsay 1983), so the number means something only beside the same number
			for simulated surveys. Counts below compare each survey with the real children's unrounded score (two scales
			{matched.real.bunching2.toFixed(2)}, four scales {matched.real.bunching4.toFixed(1)}).
		</p>
		<KindStrip
			rows={strip}
			real={matched.real.bunching2}
			max={220}
			ticks={[0, 50, 100, 150, 200]}
			realLabel="Real children:"
			axis="Bunching score on two scales (log-likelihood gain over a bell)"
		/>
		<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
		<div class="table-wrap" role="region" aria-label="Bunching by kind; scrolls sideways on small screens" tabindex="0">
			<table>
				<caption>
					Bunching on two and four scales: range across the simulated surveys, how many reach the real children, and the verdict. A
					kind matches when at least one survey in ten scores on each side of the real children; we set this rule after the first
					results.
				</caption>
				<thead>
					<tr>
						<th scope="col">Kind</th><th scope="col">Two scales</th><th scope="col">At or above</th><th scope="col">Verdict</th><th scope="col"
							>Four scales</th
						><th scope="col">At or above</th><th scope="col">Verdict</th>
					</tr>
				</thead>
				<tbody>
					{#each matched.kinds as k (k.key)}
						<tr>
							<th scope="row">{k.label}</th>
							<td class="num">{range(k.bunching2)}</td>
							<td class="num">{reach(k.bunching2)}</td>
							<td>{where(k.bunching2)}</td>
							<td class="num">{range(k.bunching4)}</td>
							<td class="num">{reach(k.bunching4)}</td>
							<td>{where(k.bunching4)}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<BunchingStrips {matched} rows={STRIP_ROWS} construction={{ sep_0_9: ['bunching2'], gap_1_4: ['bunching2', 'bunching4'] }} />
		<SeparationPath {matched} />
		<p class="prose after-figure">
			Scale models can be tuned the same way. Moving the two bells of the two-bell model apart around their shared middle, with every
			slope and both shares as fitted, raises their bunching: at 1.3 times the fitted distance they match on two scales and stay
			slightly too smooth on four, at 1.4 they match on both ({reach(bellsApart.bunching2)} and {reach(bellsApart.bunching4)} at or
			above), and at 1.5 and 2 they bunch too much. The 1.4 setting is the row "{bellsApart.label}" above; {bellsApart.pass} of 100
			of its surveys pass replication. The full sweep is Supplementary Table S10 of the journal manuscript (<code>--bell-gap</code> in steps 15
			and 18).
		</p>
		<p class="prose after-figure">
			Four groups as fitted bunch far more than the real children on both measures; smooth models with no groups bunch less, with at
			most one survey in 50 reaching the real children. Four groups 10% closer were chosen because their two-scale bunching matches;
			on four scales, which was not used to choose them, they match too, and their replication matches the real children's. The two
			bells moved 40% apart, chosen the same way, match on both as well. Three
			kinds match on one measure only: eight groups on two scales (too bunched on four), six groups on four (too smooth on two), and
			the blurred copy on four (too bunched on two; it starts from the real children's own spread, so part of its match is built in).
			Bunching measures how far the spread departs from one bell, and that alone does not show groups: a scale model with a lopsided or
			lumpy spread can imitate a few overlapping groups closely (Bauer and Curran 2003), and here a tuned version of each matches, so
			bunching cannot tell them apart. The four-scale fits also end on a boundary, with one scale that is ADHD alone, which may
			affect the four-scale score. What would overturn this: real children bunching as much as the four groups as fitted, or no more
			than a smooth bell.
		</p>
		<h3 id="mixture">Scales with groups on top</h3>
		<p class="prose">
			A factor mixture model has both: the two scales, with groups on them (Lubke and Neale 2006 show how comparing class, factor and
			mixture models can tell the kinds apart). On the real children a second group improves the log-likelihood by
			{mixture.gain.real.toFixed(1)}, more than any of the earlier surveys with no groups and far less than surveys with four groups. Third
			and fourth groups do not improve the penalized fit. A model with groups and with scales inside each group was not simulated.
		</p>
		<ReplicationStrip
			rows={[mixture.gain]}
			domain={[0.3, 400]}
			log
			ticks={[1, 10, 100]}
			format={(x) => (x < 10 ? x.toFixed(1) : Math.round(x).toString())}
			tickFormat={(x) => x.toString()}
			note="Log-likelihood gain from adding one group to the two scales, on a logarithmic axis: each gridline is ten times the one before."
		/>
	</section>

	<section aria-labelledby="fit">
		<h2 id="fit">Fit: scales against groups</h2>
		<p class="prose">
			The Bayesian information criterion (lower is better) for latent trait models with one to five scales and latent class models
			with one to eight groups, on the same 18 answers. Among these, four scales fit best ({count(bic['4'])}); the best number of groups scores
			{count(bestClassBic)}. Kass and Raftery (1995) describe a difference above 10 as very strong evidence, though two fits of the same four-scale model differed by more than that; the gap is
			{count(bestClassBic - bic['4'])}. Eight groups is the best of the group models. Nine to twelve groups, fitted the same way
			(<code>scripts/03_fit_lca.py --k-min 9 --k-max 12</code>), score worse: 105,710, 105,779, 105,860 and 105,942.
		</p>
		{#if sim.spread_fit?.['2']}
			<p class="prose">
				Letting the spread on the four scales be a mix of bell curves, with every slope re-estimated (<code>scripts/21_mixture_spread.py</code
				>), two bells score {count(sim.spread_fit['2'])}, {count(bic['4'] - sim.spread_fit['2'])} better than one; three bells score
				worse ({count(sim.spread_fit['3'])}). The four-scale fits end on a boundary (one scale is ADHD alone, with a very steep slope),
				and two separate four-scale fits differ by more than the gain from a second bell, so that gain is small next to the fitting
				noise.{#if sim.bunch}&nbsp;The smaller bell holds {percent(sim.bunch.n_bunch / sim.bunch.n_children)} of the children. Almost none of
					them has ADHD, developmental delay, a learning disability, a speech disorder or an intellectual disability (each under 1%),
					against {percent(sim.bunch.rates_rest.adhd)} with ADHD among the rest; {percent(sim.bunch.rates_bunch.anxiety)} have anxiety.{/if}
			</p>
		{/if}
		<FitBars evidence={data.evidence} scales={bic} />
		<h3 id="fit-calibration">The fit score under known truth</h3>
		<p class="prose">
			A gap of this size would mean little if group models lost to scales even on data that has groups. So in a second round
			(<code>scripts/26_fit_calibration.py</code>) we simulated 50 surveys of {count(v('children'))} children from each of five models
			fitted once to all the children, and fitted four scales with one bell, four groups and eight groups (10 starts) to each, as to
			the real children. The gap is the group model's score minus four scales' score; positive favors scales.
		</p>
		{#if fitCal}
			<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
			<div class="table-wrap" role="region" aria-label="Fit score calibration; scrolls sideways on small screens" tabindex="0">
				<table>
					<caption>Fit-score gap over four scales across 50 surveys of each model: lowest, median and highest</caption>
					<thead>
						<tr><th scope="col">Surveys built from</th><th scope="col">Four groups</th><th scope="col">Eight groups</th></tr>
					</thead>
					<tbody>
						{#each Object.entries(fitCal.generators) as [key, g] (key)}
							<tr>
								<th scope="row">{FIT_NAMES[key] ?? key}</th>
								<td class="num">{whole(g.four.low)}, {whole(g.four.median)}, {whole(g.four.high)}</td>
								<td class="num">{whole(g.eight.low)}, {whole(g.eight.median)}, {whole(g.eight.high)}</td>
							</tr>
						{/each}
						<tr>
							<th scope="row">Real children</th>
							<td class="num">{whole(fitCal.real.four)}</td>
							<td class="num">{whole(fitCal.real.eight)}</td>
						</tr>
					</tbody>
				</table>
			</div>
			<p class="prose">
				Surveys from four groups, as fitted or 10% closer, favor four groups every time. Surveys from eight groups favor four scales
				over four groups, but by far less than the real children, and put eight groups and four scales close together. Surveys from
				one or two bells favor four scales over both group models. The real children's gap over four groups falls with the scale
				surveys; over eight groups it is larger than in any survey with groups and a little smaller than in any without, so no model
				reproduces it exactly. The fit score, unlike replication and bunching, separates latent classes (groups whose diagnoses are
				independent within each group) from scales, and places the real children with scales. Groups with scales inside each were not
				simulated; such a model could fit as well as scales. Four scales also reach a higher log-likelihood than eight groups with {fewerParams}
				fewer parameters, so the gap is not only the penalty for size.
			</p>
		{/if}
		<h3 id="verdict">The verdict, check by check</h3>
		<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
		<div class="table-wrap" role="region" aria-label="Verdict by check and description; scrolls sideways on small screens" tabindex="0">
			<table>
				<caption>Could the real children have come from each description? Every kind fitted by age band and survey era.</caption>
				<thead>
					<tr>
						<th scope="col">Check</th>
						<th scope="col">Four groups as fitted</th>
						<th scope="col">Four groups 10% closer</th>
						<th scope="col">Two bells 40% apart (no groups)</th>
						<th scope="col">Eight groups</th>
						<th scope="col">Blurred copy (no groups)</th>
						<th scope="col">Smooth models (no groups)</th>
					</tr>
				</thead>
				<tbody>
					<tr>
						<th scope="row">Replication: surveys passing all four tests</th>
						<td>{kindOf(matched, 'four_groups').pass} of 100; most agree more closely than the real children</td>
						<td>{kindOf(matched, 'sep_0_9').pass} of 100; real children mid-range</td>
						<td>{bellsApart.pass} of 100</td>
						<td>{kindOf(matched, 'eight_groups').pass} of 100</td>
						<td>{kindOf(matched, 'blurred_copy').pass} of 100</td>
						<td>{['smooth_bell', 'three_scales', 'two_bells'].map((k) => kindOf(matched, k).pass).join(', ')} of 100</td>
					</tr>
					<tr>
						<th scope="row">Bunching, two scales</th>
						<td>Too bunched ({reach(kindOf(matched, 'four_groups').bunching2)} at or above)</td>
						<td>Matches, by construction</td>
						<td>Matches, by construction</td>
						<td>{where(kindOf(matched, 'eight_groups').bunching2)} ({reach(kindOf(matched, 'eight_groups').bunching2)} at or above)</td>
						<td>Too bunched ({reach(kindOf(matched, 'blurred_copy').bunching2)} at or above)</td>
						<td>Too smooth (at most 1 of 50)</td>
					</tr>
					<tr>
						<th scope="row">Bunching, four scales</th>
						<td>Too bunched ({reach(kindOf(matched, 'four_groups').bunching4)})</td>
						<td>Matches ({reach(kindOf(matched, 'sep_0_9').bunching4)} at or above)</td>
						<td>Matches, by construction ({reach(bellsApart.bunching4)} at or above)</td>
						<td>{where(kindOf(matched, 'eight_groups').bunching4)} ({reach(kindOf(matched, 'eight_groups').bunching4)} at or above)</td>
						<td>Matches ({reach(kindOf(matched, 'blurred_copy').bunching4)} at or above)</td>
						<td>Too smooth (at most 1 of 50)</td>
					</tr>
					<tr>
						<th scope="row">Fit score (lower is better)</th>
						<td>{count(data.evidence.model_comparison.find((m) => m.family === 'latent class' && m.size === 4)?.bic ?? NaN)}</td>
						<td>None: a simulation setting, never fitted to the children</td>
						<td>None: a simulation setting, never fitted to the children</td>
						<td>{count(bestClassBic)}</td>
						<td>None: not a fitted model</td>
						<td>Four scales {count(bic['4'])}{#if sim.spread_fit?.['2']}; two bells {count(sim.spread_fit['2'])}{/if}</td>
					</tr>
					<tr>
						<th scope="row">Fit score under known truth: does the real gap fall with this kind's surveys?</th>
						<td>No: its surveys always favor groups</td>
						<td>No: its surveys always favor groups</td>
						<td>Not run at this setting (two bells as fitted: yes)</td>
						<td>No: its surveys favor scales far less</td>
						<td>Not run</td>
						<td>Yes (smooth bell and two bells)</td>
					</tr>
					<tr>
						<th scope="row">Overall</th>
						<td>Ruled out</td>
						<td>Matches replication and bunching; ruled out by the calibrated fit score</td>
						<td>Matches replication and bunching, both by construction; consistent with fit</td>
						<td>Matches one bunching measure; ruled out by the calibrated fit score</td>
						<td>Matches one bunching measure</td>
						<td>Too smooth on bunching; consistent with fit</td>
					</tr>
				</tbody>
			</table>
		</div>
	</section>

	<section aria-labelledby="outcomes">
		<h2 id="outcomes">Outcomes the models never saw</h2>
		<p class="prose">
			Three answers were kept out of every model: whether the parent rates the child's autism as severe, whether the child went without
			needed health care in the past year, and whether the child visited an emergency room. Rates use the survey's weights, with 95%
			intervals that account for the survey's design (strata by year, state and the survey's stratum; one child per household).
		</p>
		<OutcomePanels outcomes={extras.outcomes} model={data.model} />
		<p class="prose after-figure">
			The parent's severity rating rises with developmental and language diagnoses; going without care and emergency visits rise with
			mental-health and behavioral diagnoses. The group differences are these two gradients, cut into four. Any partition of these children
			would differ on answers that go with the diagnoses it was built from, so group differences are weak evidence that groups are
			real.
		</p>
		<h3>Prediction on the 2025 survey</h3>
		<div class="narrow">
			<GainBars rows={gainRows} />
		</div>
		<p class="prose after-figure">
			Each answer was predicted for the 2025 children from models fit on 2016 to 2024 and scored by log loss against a model that knows
			only how many diagnoses a child has. The table gives every model's percent improvement over the count with a 95% interval from
			200 refits on resampled children (the groups and scales held as fitted). The group label alone predicts emergency visits clearly
			worse than the count; adding the group to the count helps severity. None of these predicts well.
		</p>
		{#if sim.prediction}
			<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
			<div class="table-wrap" role="region" aria-label="Prediction with intervals; scrolls sideways on small screens" tabindex="0">
				<table>
					<caption>Percent improvement in log loss over the count of diagnoses on the 2025 children (positive is better), with 95% intervals</caption>
					<thead><tr><th scope="col">Predictor</th><th scope="col">Severity</th><th scope="col">Missed care</th><th scope="col">Emergency visits</th></tr></thead>
					<tbody>
						{#each PREDICTORS as [model, label]}
							<tr>
								<th scope="row">{label}</th>
								{#each OUTCOME_KEYS as o}
									{@const r = pred(o, model)}
									<td class="num">{r ? `${signed(r.improvement)} (${signed(r.refit_low)} to ${signed(r.refit_high)})` : ''}</td>
								{/each}
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
		{#if sim.care_within}
			<h3 id="care-within">Missed care inside each group</h3>
			<p class="prose">
				Going without needed care rises with the number of diagnoses inside most groups too, clearly in the mental health and behavior
				group and with overlapping intervals elsewhere, so much of the group difference is the count's. Weighted, with design-based 95% intervals; cells with fewer than 30 children are left blank.
			</p>
			<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
			<div class="table-wrap" role="region" aria-label="Missed care by count within group; scrolls sideways on small screens" tabindex="0">
				<table>
					<caption>Went without needed care in the past year (%), by group and number of diagnoses</caption>
					<thead><tr><th scope="col">Group</th>{#each COUNT_BANDS as b}<th scope="col">{b}</th>{/each}</tr></thead>
					<tbody>
						{#each GROUP_ORDER as g}
							<tr>
								<th scope="row">{g}</th>
								{#each COUNT_BANDS as b}
									{@const c = careCell(g, b)}
									<td class="num">{c && c.share !== null ? `${(100 * c.share).toFixed(1)} (${(100 * (c.low ?? 0)).toFixed(0)} to ${(100 * (c.high ?? 0)).toFixed(0)})` : ''}</td>
								{/each}
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</section>

	<section aria-labelledby="literature">
		<h2 id="literature">Related work</h2>
		<p class="prose">
			That replication and stability can be high when there are no clusters is not new. Ben-David, von Luxburg and Pál (2006) showed
			that for large samples a clustering is stable whenever its objective has a single best solution, whether or not the data have
			cluster structure; von Luxburg (2010) reviews the consequences. Hennig (2007), the source of the 0.75 stability mark, warns that
			stable clusters need not be valid. Our held-out-years test is close to Tibshirani and Walther's (2005) prediction strength, which also
			clusters two halves of the data and asks whether one half's clusters predict the other's. Latent class models are known to find
			classes in data that vary continuously, especially in large samples (Bauer and Curran 2003; Lubke and Neale 2006), and an
			estimate of a latent distribution with no assumed shape always comes out as a few discrete points (Lindsay 1983), which is why
			our bunching measure means something only beside simulated data. Choosing the number of classes is itself hard (Nylund,
			Asparouhov and Muthén 2007). The remedy we use, simulating from a fitted model with no clusters
			to calibrate a validation index, follows Hennig and Lin (2015), and is close to the null references of the gap statistic
			(Tibshirani, Walther and Hastie 2001), of SigClust (Liu and colleagues 2008), and of taxometric analysis, where the comparison
			curve fit index judges real results against simulated categorical and dimensional data matched to the sample (Ruscio and
			colleagues 2017) and of Dinga and colleagues (2019), who found that reported depression "biotypes" did not
			exceed what a single Gaussian distribution produces.
		</p>
		<p class="prose">
			In autism, co-occurring conditions have been clustered before, for example in medical claims for young children, which gave
			three clusters including one dominated by developmental delays (Vargason and colleagues 2019). Subtyping studies seldom
			replicate their groups at all: 9% of the 156 studies reviewed by Agelink van Rentergem and
			colleagues (2021) used independent replication, and 2 of the 19 reviewed by Wolfers and colleagues (2019) reported one. A
			meta-analysis of taxometric studies found dimensional results about five times as often as categorical ones, and found that
			studies calibrated against simulated comparison data were more likely to find dimensions (Haslam and colleagues 2020); autism
			versus no autism was among the few constructs with good support for a category, which is a different question from types within
			autism. Factor mixture models in autism have found hybrids of dimensions and classes (Georgiades and colleagues 2013). What we
			add is narrow: the replication tests autism subtyping relies on, calibrated against realistic data with no groups, on a large
			national survey, with the result that much of such data passes.
		</p>
		<ol class="refs">
			<li>Agelink van Rentergem JA, et al. (2021). Validation strategies for subtypes in psychiatry: a systematic review of research on autism spectrum disorder. <em>Clinical Psychology Review</em> 87:102033. <a href="https://doi.org/10.1016/j.cpr.2021.102033">doi</a></li>
			<li>Bauer DJ, Curran PJ (2003). Distributional assumptions of growth mixture models. <em>Psychological Methods</em> 8:338-363. <a href="https://doi.org/10.1037/1082-989X.8.3.338">doi</a></li>
			<li>Ben-David S, von Luxburg U, Pál D (2006). A sober look at clustering stability. <em>COLT</em>. <a href="https://doi.org/10.1007/11776420_4">doi</a></li>
			<li>Dinga R, et al. (2019). Evaluating the evidence for biotypes of depression. <em>NeuroImage: Clinical</em> 22:101796. <a href="https://doi.org/10.1016/j.nicl.2019.101796">doi</a></li>
			<li>Georgiades S, et al. (2013). Investigating phenotypic heterogeneity in children with autism spectrum disorder: a factor mixture modeling approach. <em>J Child Psychol Psychiatry</em> 54:206-215. <a href="https://doi.org/10.1111/j.1469-7610.2012.02588.x">doi</a></li>
			<li>Haslam N, et al. (2020). Dimensions over categories: a meta-analysis of taxometric research. <em>Psychological Medicine</em> 50:1418-1432. <a href="https://doi.org/10.1017/S003329172000183X">doi</a></li>
			<li>Hennig C (2007). Cluster-wise assessment of cluster stability. <em>Computational Statistics and Data Analysis</em> 52:258-271.</li>
			<li>Hennig C, Lin CJ (2015). Flexible parametric bootstrap for testing homogeneity against clustering and assessing the number of clusters. <em>Statistics and Computing</em> 25:821-833. <a href="https://doi.org/10.1007/s11222-015-9566-5">doi</a></li>
			<li>Kass RE, Raftery AE (1995). Bayes factors. <em>JASA</em> 90:773-795.</li>
			<li>Lindsay BG (1983). The geometry of mixture likelihoods: a general theory. <em>Annals of Statistics</em> 11:86-94. <a href="https://doi.org/10.1214/aos/1176346059">doi</a></li>
			<li>Liu Y, Hayes DN, Nobel A, Marron JS (2008). Statistical significance of clustering for high-dimension, low-sample size data. <em>JASA</em> 103:1281-1293.</li>
			<li>Litman A, et al. (2025). Decomposition of phenotypic heterogeneity in autism reveals underlying genetic programs. <em>Nature Genetics</em> 57:1611-1619. <a href="https://doi.org/10.1038/s41588-025-02224-z">doi</a></li>
			<li>Lubke GH, Neale MC (2006). Distinguishing between latent classes and continuous factors. <em>Multivariate Behavioral Research</em> 41:499-532.</li>
			<li>Markon KE, Krueger RF (2006). Information-theoretic latent distribution modeling. <em>Psychological Methods</em> 11:228-243. <a href="https://doi.org/10.1037/1082-989X.11.3.228">doi</a></li>
			<li>Nylund KL, Asparouhov T, Muthén BO (2007). Deciding on the number of classes in latent class analysis and growth mixture modeling: a Monte Carlo simulation study. <em>Structural Equation Modeling</em> 14:535-569.</li>
			<li>Ruscio J, Carney LM, Dever L, Pliskin M, Wang SB (2017). Using the comparison curve fit index (CCFI) in taxometric analyses. <em>Psychological Assessment</em>. <a href="https://doi.org/10.1037/pas0000522">doi</a></li>
			<li>Steinley D (2004). Properties of the Hubert-Arabie adjusted Rand index. <em>Psychological Methods</em> 9:386-396. <a href="https://doi.org/10.1037/1082-989X.9.3.386">doi</a></li>
			<li>Tibshirani R, Walther G (2005). Cluster validation by prediction strength. <em>Journal of Computational and Graphical Statistics</em> 14:511-528. <a href="https://doi.org/10.1198/106186005X59243">doi</a></li>
			<li>Tibshirani R, Walther G, Hastie T (2001). Estimating the number of clusters in a data set via the gap statistic. <em>JRSS B</em> 63:411-423. <a href="https://doi.org/10.1111/1467-9868.00293">doi</a></li>
			<li>Vargason T, Frye RE, McGuinness DL, Hahn J (2019). Clustering of co-occurring conditions in autism spectrum disorder during early childhood. <em>Autism Research</em> 12:1272-1285. <a href="https://doi.org/10.1002/aur.2128">doi</a></li>
			<li>von Luxburg U (2010). Clustering stability: an overview. <em>Foundations and Trends in Machine Learning</em> 2:235-274.</li>
			<li>Wolfers T, et al. (2019). From pattern classification to stratification. <em>Neuroscience and Biobehavioral Reviews</em> 104:240-254. <a href="https://doi.org/10.1016/j.neubiorev.2019.07.010">doi</a></li>
		</ol>
	</section>

	<section aria-labelledby="recipe">
		<h2 id="recipe">The recipe: check your checks</h2>
		<ol class="prose">
			<li>Fit your clustering model and a continuous alternative with no clusters (here, latent class and latent trait models).</li>
			<li>Simulate many datasets of the real size from each fitted model, keeping the real covariates your checks split on and letting answers depend on them where the real ones do.</li>
			<li>Run every validation check on every simulated dataset exactly as on the real data.</li>
			<li>Report the real value beside both simulated ranges. A check supports clusters only if the ranges separate and the real value falls with the clustered one.</li>
		</ol>
		<p class="prose">
			Code: <code>scripts/15_replication_calibration.py</code> (the replication tests, with <code>--scales</code>,
			<code>--depend-on</code> and <code>--types-k</code>), <code>scripts/14_shape_and_stability.py</code> and
			<code>scripts/18_smooth_nulls.py</code> (bunching, with <code>--class-k</code> for surveys with more groups), and
			<code>scripts/19_null_checks.py</code> (how fair a copy the simulated surveys are). <code>--separation</code> pulls groups together,
			<code>--measure-scales 4</code> scores bunching on four scales, <code>--bell-gap</code> moves the two bells apart,
			<code>--select-k</code> chooses the number of groups inside each survey, <code>scripts/26_fit_calibration.py</code> calibrates
			the fit score, and <code>hpc/</code> runs any of them in pieces on a cluster. All in
			the <a href={REPO}>repository</a> under the MIT license.
		</p>
	</section>

	<section aria-labelledby="limits">
		<h2 id="limits">Limits</h2>
		<ul class="prose">
			<li>The answers are diagnoses a parent reports, in a survey that sees each child once. They depend on access to evaluation as well as on the child, and they cannot show change over time.</li>
			<li>Only children with all 18 answers are fit: {count(v('children'))} of {count(data.context.funnel.n_main_2016_2024)} in 2016 to 2024, and {count(v('children_2025'))} of {count(data.context.funnel.n_2025)} in 2025.</li>
			<li>Models are fit without survey weights and describe the surveyed children; weights enter the group shares and the outcome rates.</li>
			<li>Replication here is across years and ages of one survey with one questionnaire, which is easier to pass than replication in an independent sample.</li>
			<li>Simulated comparisons rest on 100 surveys for replication and 50 to 100 for bunching; a pass count near 50 is uncertain by about 10 either way.</li>
			<li>The separation of 0.9 and the bell distance of 1.4 were chosen to match bunching, so those matches are built in. The bell sweep was added after a first round of review.</li>
			<li>Choosing the number of groups inside simulated surveys used 50 resamples per number instead of the 200 used on the real children, and the refitted scale models of that round gave slightly different surveys.</li>
			<li>The fit score was calibrated with models fitted once to all the children, and with five group and scale models only. No model with both groups and scales inside each group was simulated, and such a model could fit as well as scales.</li>
			<li>On the ages 6 to 11 refit most surveys of most kinds agree more closely than the real children (all but groups pulled 30% or more toward each other): no model here captures how the age bands differ.</li>
			<li>Latent class analysis assumes diagnoses are unrelated within a group; where that fails it adds groups to absorb the association, one way a smooth spread comes out as groups.</li>
			<li>No autistic people or families took part in designing this or analyzing the data. An autistic adult read the site and paper before they were finished and commented on language and framing. It has not been peer reviewed.</li>
			<li>Every answer is a parent's report about a child aged 6 to 17: there is no self-report and there are no adults, and sleep, gut and feeding problems are not among the 18 items.</li>
		</ul>
	</section>
</article>

<style>
	.intro {
		padding-block: clamp(2rem, 5vw, 3rem) 1rem;
	}
	.toc {
		display: flex;
		flex-wrap: wrap;
		gap: 0.4rem 1.1rem;
		margin-top: 1rem;
		font-size: var(--step--1);
	}
	section {
		padding-block: 2rem 0.5rem;
		scroll-margin-top: 3.5rem;
	}
	h3 {
		margin-top: 2rem;
	}
	.kind-pick {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem;
		margin-block: 1rem 0.25rem;
		font-size: var(--step--1);
	}
	.kind-pick button {
		font: inherit;
		color: var(--ink);
		background: #fff;
		border: 1px solid var(--rule);
		border-radius: 999px;
		padding: 0.25rem 0.8rem;
		cursor: pointer;
	}
	.kind-pick button[aria-pressed='true'] {
		background: var(--ink);
		border-color: var(--ink);
		color: #fff;
	}
	th.subhead {
		text-align: left;
		font-style: italic;
		padding-top: 0.75rem;
	}
	.table-wrap {
		overflow-x: auto;
		margin-block: 1rem;
	}
	table {
		border-collapse: collapse;
		font-size: var(--step--1);
		min-width: 40rem;
	}
	caption {
		text-align: left;
		color: var(--ink-2);
		padding-bottom: 0.4rem;
	}
	th,
	td {
		text-align: left;
		padding: 0.35rem 0.75rem 0.35rem 0;
		border-bottom: 1px solid var(--rule);
		vertical-align: top;
		font-weight: 400;
	}
	thead th {
		font-weight: 600;
	}
	.num {
		font-variant-numeric: tabular-nums;
		white-space: nowrap;
	}
	.beats {
		color: var(--ink-2);
	}
	.note {
		font-size: var(--step--1);
		color: var(--ink-2);
		max-width: 46rem;
	}
	.after-figure {
		margin-top: 1.25rem;
	}
	.narrow {
		max-width: 30rem;
	}
	.refs {
		font-size: var(--step--1);
		max-width: 48rem;
		padding-left: 1.25rem;
	}
	.refs li + li {
		margin-top: 0.35rem;
	}
</style>
