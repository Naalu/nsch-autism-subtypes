<script lang="ts">
	import { onMount } from 'svelte';
	import ChecksChart from '#lib/components/ChecksChart.svelte';
	import ChildMap from '#lib/components/ChildMap.svelte';
	import FlipReplay from '#lib/components/FlipReplay.svelte';
	import Note from '#lib/components/Note.svelte';
	import GainBars from '#lib/components/GainBars.svelte';
	import ProfileRow from '#lib/components/ProfileRow.svelte';
	import CareDots from '#lib/components/CareDots.svelte';
	import StoryGuide from '#lib/components/StoryGuide.svelte';
	import SeparationPath from '#lib/components/SeparationPath.svelte';
	import { loadData, type Bunching, type Children, type MatchedKind, type Profiles } from '#lib/data.ts';
	import { improvementOverCount, kindOf, lowestOf, matchedRows } from '#lib/evidence.ts';
	import { resolve } from '$app/paths';
	import { percent } from '#lib/groups.ts';

	let { data } = $props();

	const REPO = 'https://github.com/Naalu/nsch-autism-subtypes';
	const LITMAN = 'https://doi.org/10.1038/s41588-025-02224-z';
	const STEINLEY = 'https://doi.org/10.1037/1082-989X.9.3.386';
	const TOTAL = 4;
	const evidence = (anchor: string) => `${resolve('evidence/')}#${anchor}`;

	const steps = [
		{ id: 'child', label: 'One child, two labels' },
		{ id: 'tests', label: 'Replication passes without groups' },
		{ id: 'apart', label: 'A second check narrows it' },
		{ id: 'meaning', label: 'What it means' }
	];

	const extras = $derived(data.extras);
	const sim = $derived(data.simulations);
	const n = $derived(data.numbers.children.value.toLocaleString('en-US'));
	const example = $derived(data.context.example);
	const names = $derived(data.model.classes.map((c) => c.short_name));
	const [first, second] = $derived(
		example.class_probabilities
			.map((p, group) => ({ p, group, name: data.model.classes[group].short_name }))
			.sort((a, b) => b.p - a.p)
	);
	const followed = $derived(extras.followed);
	const sides = $derived(
		followed.by_group
			.map((count, group) => ({ count, group }))
			.filter((g) => g.count > 0)
			.sort((a, b) => b.count - a.count)
	);

	// Every simulation number comes from simulations.json "matched", counted in Python from the full-precision tables.
	const matched = $derived(sim.matched);
	const MARK = $derived(matched.pass_mark);
	const STRICT = $derived(matched.strict_mark);
	const kind = (key: string) => kindOf(matched, key);
	const four = $derived(kind('four_groups'));
	const tuned = $derived(kind('sep_0_9'));
	const twoBells = $derived(kind('two_bells'));
	const smooth = $derived(kind('smooth_bell'));
	const threeScales = $derived(kind('three_scales'));
	const blurred = $derived(kind('blurred_copy'));
	const sixGroups = $derived(kind('six_groups'));
	const eightGroups = $derived(kind('eight_groups'));
	const noGroups = $derived(matched.kinds.filter((k) => k.family === 'scales' && k.scores));
	const smoothModels = $derived([smooth, threeScales, twoBells]);
	const noGroupPass = $derived(noGroups.map((k) => k.pass));
	const sweep = (s: number) => matched.kinds.find((k) => k.separation === s)!;
	const real = $derived(matched.real);
	const realScores = $derived(Object.values(real.replication));
	const realLowest = $derived(Math.min(...realScores));
	const realBunch2 = $derived(Math.round(real.bunching2));
	const realBunch4 = $derived(real.bunching4.toFixed(1));
	const rows = $derived(matchedRows(matched, { circles: 'two_bells', squares: 'four_groups', open: 'sep_0_9' }));
	const lowest = $derived({ none: lowestOf(twoBells), types: lowestOf(four), eight: lowestOf(tuned) });
	const chartNames = { none: 'with no groups (two bells)', types: 'with four groups as fitted', eight: 'with four groups 10% closer' };
	// The test on which the real children rank lowest against every kind, and how many surveys of each kind beat them there.
	const YOUNGER = 'age 6-11 refit';
	const youngerAbove = $derived(matched.kinds.filter((k) => k.scores).map((k) => k.above_real[YOUNGER]));
	const midRange = (k: MatchedKind) => Object.values(k.above_real).filter((a) => a >= 20 && a <= 80).length;
	const WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
	const word = (k: number) => WORDS[k] ?? String(k);
	const list = (xs: (string | number)[]) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`);
	const span = (xs: number[]) => (Math.min(...xs) === Math.max(...xs) ? `${Math.min(...xs)}` : `${Math.min(...xs)} to ${Math.max(...xs)}`);
	const range = (b: Bunching | null) => (b ? `${Math.round(b.low)} to ${Math.round(b.high)}` : 'not run');
	const reach = (b: Bunching | null) => (b ? `${b.at_or_above} of ${b.n}` : '');
	const inside = (b: Bunching | null) => b !== null && b.at_or_above > 0 && b.at_or_above < b.n;
	const verdict = (b: Bunching | null) => (b === null ? 'Not run' : b.at_or_above === b.n ? 'Too bunched' : b.at_or_above <= 1 ? 'Too smooth' : 'Matches');

	// How many of the four tests the real children pass at the stricter mark.
	const strictFails = $derived(realScores.filter((v) => v < STRICT).length);

	// How the followed answers and the unsure share behave in simulated surveys (step 19).
	const copy = $derived(sim.copy);

	// Fit: four scales against the best number of groups.
	const scalesBic = $derived(extras.scales_bic['4']);
	const groupFits = $derived(data.evidence.model_comparison.filter((m) => m.family === 'latent class'));
	const bestGroups = $derived(groupFits.reduce((a, b) => (b.bic < a.bic ? b : a)));
	const fitGap = $derived(Math.round(bestGroups.bic - scalesBic).toLocaleString('en-US'));
	const fourGroups = $derived(groupFits.find((m) => m.size === 4) ?? bestGroups);
	const gapFour = $derived(Math.round(fourGroups.bic - scalesBic).toLocaleString('en-US'));

	// Prediction on the 2025 children, against a count of diagnoses, with 95% intervals from 200 refits.
	const pred = (outcome: string, model: string) => sim.prediction?.find((r) => r.outcome === outcome && r.model === model);
	const OUTCOMES = ['severity', 'forgone_care', 'er_visits'];
	const gainRows = $derived(
		[
			{ label: 'Parent chose "severe" for the child\'s autism', key: 'severity' },
			{ label: 'Needed health care and did not get it', key: 'forgone_care' },
			{ label: 'Visited an emergency room in the past year', key: 'er_visits' }
		].map((r) => {
			const found = improvementOverCount(data.outcomes.heldout_2025, r.key);
			const of = (m: string) => found.find((x) => x.model === m)!.percent;
			return { label: r.label, group: of('class'), scales: of('factor scores'), all: of('all 18 flags') };
		})
	);
	const labelClearlyWorse = $derived(OUTCOMES.filter((o) => (pred(o, 'class')?.refit_high ?? 0) < 0).length);
	const labelHelpsCount = $derived(OUTCOMES.filter((o) => (pred(o, 'both')?.refit_low ?? 0) > 0));
	const pct1 = (v: number | undefined) => (v === undefined ? '' : `${v > 0 ? '+' : ''}${v.toFixed(1)}%`);
	const OUTCOME_WORDS: Record<string, string> = { severity: 'severity', forgone_care: 'missed care', er_visits: 'emergency visits' };

	// Missed care by number of diagnoses inside each group (step 24).
	const within = (group: string) => (sim.care_within ?? []).filter((r) => r.group === group && r.share !== null);
	const share = (key: string) => percent(data.numbers[key].value);
	const unsure = $derived(percent(data.numbers.share_best_fit_below_80.value));
	const care = $derived(extras.outcomes.forgone_care.by_group);

	let map = $state<{ children: Children; profiles: Profiles } | null>(null);
	let failure = $state<string | null>(null);
	const exampleRow = $derived(map ? map.profiles.answers.indexOf(example.answers) : -1);

	onMount(async () => {
		try {
			const [children, profiles] = await Promise.all([loadData<Children>('children.json'), loadData<Profiles>('profiles.json')]);
			map = { children, profiles };
		} catch (error) {
			failure = error instanceof Error ? error.message : String(error);
		}
	});
</script>

<svelte:head>
	<title>Subtypes or scales? Co-occurring diagnoses in autistic children</title>
</svelte:head>

<article>
	<section class="opening wide">
		<h1>Our four groups replicated. So did {twoBells.pass} of {twoBells.surveys} simulated surveys with no groups in them.</h1>
		<p class="standfirst">
			The groups sort autistic children by the other diagnoses their parents report, such as ADHD and anxiety. Finding the same
			groups again is the usual test of subtypes. Here it does not settle whether the groups are real.
		</p>
		<p class="lede">
			In 2025 a widely reported study in Nature Genetics announced four subtypes of autism, and studies like it treat replication
			as their strongest evidence: build the groups again from other children and see whether they come back. We sorted {n}
			autistic children into four groups, and ours came back. So did most surveys we simulated in which children have no groups at
			all. A second check, of how tightly the children bunch together, says more: these children's diagnoses are less bunched than
			our four groups imply and more bunched than smooth scales almost ever produce. The evidence leans toward groups that overlap,
			and does not rule out scales that are filled unevenly.
		</p>
		<p class="byline">
			By Chris Reger and Haley Berger, graduate students at Northern Arizona University, for a course on finding groups in data. A
			class project, not peer reviewed, and no autistic person helped shape it. <a href={resolve('evidence/')}>Evidence</a>,
			<a href="{REPO}/tree/main/paper">paper</a>, <a href={REPO}>code</a>.
		</p>
	</section>

	<StoryGuide {steps} />

	<section class="wide step" id="child" aria-labelledby="child-h">
		<p class="role">1 of {TOTAL}</p>
		<h2 id="child-h">One child, two labels</h2>
		<p class="prose">
			Picture an autistic child who also has ADHD and anxiety, and none of the other 16 conditions we used from the National
			Survey of Children's Health. Among the {n} autistic children aged 6 to 17 in the 2016 to 2024 surveys, {example.count} have
			exactly those answers.
		</p>
		<div class="example">
			<ProfileRow answers={example.answers} conditions={data.model.conditions} />
		</div>
		<p class="prose">
			We sorted all {n} children into four groups with a latent class model, a common way to look for subtypes. Two words matter
			from here on. A sorting always produces <strong>groups</strong>; <strong>types</strong> would be real divisions among
			children, which groups might or might not reflect. What we sorted is the list of other diagnoses a parent reports for an
			autistic child; autism itself was not sorted. We named our groups after the diagnoses common in each: {names[0]}
			({share('weighted_share_fewer')} of autistic children in the US), {names[1]} ({share('weighted_share_developmental')}),
			{names[2]} ({share('weighted_share_mental_health')}) and {names[3]} ({share('weighted_share_both')}).<Note label="About the shares"
				>The models are fit without the survey's weights and describe the surveyed children. The shares and the care rates in step 4
				use the weights, so they estimate all US autistic children aged 6 to 17 whose parent reports a current diagnosis. The shares
				round to 101%. We use four groups because four was the largest number whose groups all came back when the children were
				resampled. Among models with groups, the fit score prefers eight.</Note
			>
		</p>
		<p class="prose">
			Then we checked how much the result depends on which families happened to answer. We redrew the real families at random
			{followed.resamples} times, so that some appear twice and some not at all, and sorted each redraw again. These answers were put
			in the {names[sides[0].group]} group {sides[0].count} times and in the {names[sides[1].group]} group {sides[1].count} times.{#if copy}<Note label="A second run"
					>With other random draws, {copy.labels.real.row_stays} and {copy.labels.real.resamples - copy.labels.real.row_stays}.</Note
				>{/if}
		</p>
		<FlipReplay sequence={followed.sequence} {names} />
		<p class="prose">
			The answers never changed. The label changed because these answers sit on a border between two groups: the main sorting
			itself gave them {percent(first.p)} {first.name} and {percent(second.p)} {second.name}, and each redraw moves the border a
			little. The sorting is less than 80% sure about {unsure} of all the children{#if copy}, much as in one simulated survey with
				four real groups ({percent(copy.labels.four_types.unsure_share)}) and one without ({percent(copy.labels.no_types.unsure_share)}){/if}.
		</p>
		{#if map}
			<ChildMap
				children={map.children}
				profiles={map.profiles}
				model={data.model}
				colorBy="group"
				label="Map of {n} autistic children, colored by group"
				highlight={exampleRow < 0 ? undefined : exampleRow}
			/>
			<p class="caption">
				Every real child, colored by group: across, more developmental and language diagnoses; up, more mental-health and
				behavioral ones. Ringed: the {example.count} children with ADHD and anxiety only. Eighteen yes-or-no answers place a
				child only roughly, so children with identical answers are spread out a little and each position is approximate. Paler dots are children the sorting is less than 80% sure about.
			</p>
		{:else if failure}
			<p role="alert">The map could not load. {failure} Reloading the page usually fixes this.</p>
		{:else}
			<p class="loading">Loading the {n} children.</p>
		{/if}
		<p class="prose">
			A label that changes when nothing about the child has changed is a poor basis for deciding what a child needs. But borders
			like this one appear in any sorting, even of children who do come in types, so a flipping label cannot tell us whether types
			exist.{#if copy}<Note label="Borders in simulated surveys"
					>In one simulated survey with four real groups like ours (step 2 explains these), the same answers kept their usual group in
					{copy.labels.four_types.row_stays} of {copy.labels.four_types.resamples} redraws; in one with no groups, {copy.labels.no_types
						.row_stays} of {copy.labels.no_types.resamples}. The real children's label flips more than either.</Note
				>{/if} That takes tests, starting with the one subtype studies treat as their strongest.
		</p>
	</section>

	<section class="wide step" id="tests" aria-labelledby="tests-h">
		<p class="role">2 of {TOTAL}</p>
		<h2 id="tests-h">Replication passes without groups</h2>
		<p class="prose">
			Replication is the evidence subtype studies point to as their strongest. Few run it: 9% of the 156 studies in one review.<Note
				label="Source"
				>Agelink van Rentergem and colleagues (2021). Most of the studies they reviewed instead compared groups on outside measures.</Note
			>
			The idea is simple: build the groups twice, then score how alike the two sortings are, from 0 (no better than chance) to 1
			(identical). Before fitting anything we set the pass mark at {MARK}.<Note label="About the score and the pass mark"
				>The score is the adjusted Rand index, which compares every pair of children and corrects for chance. 0.65 is the lower
				bound of "moderate" agreement in a widely cited guide (<a href={STEINLEY}>Steinley 2004</a>), written for agreement with a
				known true grouping; we use it for agreement between two fitted ones.</Note
			>
		</p>
		<p class="prose">
			We ran it four ways. Two are replication on different children: groups built on 2016 to 2021 against groups built on 2022 to
			2024, and groups built on 2016 to 2024 against the 2025 survey, which we kept aside until the end. Two are easier, because
			they reuse children: the children aged 6 to 11, then 12 to 17, sorted on their own and compared with the groups built on
			everyone. Our groups passed all four, scoring {list(realScores.map((v) => v.toFixed(2)))}: largely the same groups each time.
		</p>
		<p class="prose">
			Then we simulated surveys, {four.surveys} of each kind. Each holds {n} made-up children, each keeping a real child's age band and
			survey year, with answers drawn from a model fitted to the real children of that age band and survey era. The kinds differ only
			in how children are built:
		</p>
		<ul class="prose defs">
			<li>
				<strong>Four groups as fitted</strong>: each child belongs to one of our four groups, treated as real.<Note label="How"
					>Our four-group model, fitted separately for each age band (6 to 11, 12 to 17) and survey era (2016 to 2021, 2022 on),
					then used to generate children. Children in a group share its rate of each diagnosis.</Note
				>
			</li>
			<li>
				<strong>Four groups pulled closer</strong>: the same four groups with every group's diagnosis rates moved part of the way
				toward the overall rates, so the groups overlap more. We tried several distances; one of them, 10% closer, matters in step 3.<Note
					label="How"
					>Each group keeps a share of its fitted distance from the overall rates: 0.9 is 10% closer. Group sizes and how common each
					diagnosis is stay as fitted. Every distance uses the same random draws, so the surveys differ only in how far apart the
					groups are. We added this sweep after seeing the first results.</Note
				>
			</li>
			<li>
				<strong>No groups (scales)</strong>: every child has more or less of a few things, the way people vary in height without
				coming in "tall" and "short" kinds. We built four versions: a smooth bell on four scales, a smooth bell on three, a mix of
				two bells, and a blurred copy of the real children's own spread.<Note label="How"
					>Four scales fit best among scale models. "Two bells" lets the children's spread along the scales be a mix of two bell
					curves; it is the best-fitting model we found. A mix of two bells is itself a two-part model, but children in it differ
					only by position on the scales, so we count it with the scale models. The blurred copy starts from the spread estimated
					from the real children and blurs it. The two-bell model and the blurred copy were added after the first results.</Note
				>
			</li>
		</ul>
		<p class="look">
			What to look for: the black bars are the real children; green circles are surveys with no groups (two bells); filled squares
			are surveys with our four groups as fitted; open squares are surveys with the four groups 10% closer. Slide the pass mark and
			watch the counts.
		</p>
		<ChecksChart {rows} {lowest} fixed={MARK} names={chartNames} third="square" />
		<p class="prose">
			A pass does not need groups. With our four groups as fitted, {four.pass} of {four.surveys} surveys passed all four tests.
			With no groups at all, {span(noGroupPass)} of 100 passed, depending on the version: {threeScales.pass} with three scales,
			{twoBells.pass} with two bells, {smooth.pass} with a smooth bell and {blurred.pass} with the blurred copy.<Note
				label="Uncertainty"
				>With 100 surveys of a kind, a count near the middle is uncertain by about 10 either way. For two bells, the 95% interval
				on {twoBells.pass} runs from {Math.round(100 * twoBells.pass_interval[0])} to {Math.round(100 * twoBells.pass_interval[1])}.</Note
			>
		</p>
		<p class="prose">
			The pass rate follows how far apart the groups are. Pulled 20% closer, four groups pass {sweep(0.8).pass} times in 100; 10%
			closer, {tuned.pass}; as fitted, {four.pass}. So a pass does rule out groups that overlap heavily, and six groups pass only
			{sixGroups.pass} times. What it cannot do is tell groups that overlap a little from no groups at all.
		</p>
		<p class="prose">
			Where the real children land says one more thing. On the test of the children aged 6 to 11, {four.above_real[YOUNGER]} of 100
			surveys with our four groups as fitted agree more closely than the real children, and on the held-out years
			{four.above_real['held-out years']}: our own model says these children should replicate better than they do.<Note
				label="A misfit every kind shares"
				>On the ages 6 to 11 test, most surveys of every kind agree more closely than the real children ({span(youngerAbove)} of 100),
				so none of these models captures how the two age bands differ.</Note
			><Note label="A stricter mark"
				>At {STRICT}, just above the real children's lowest score of {realLowest.toFixed(3)}, the real children fail {word(strictFails)}
				test (held-out years). {four.pass_strict} surveys with the four groups as fitted still pass, {tuned.pass_strict} with the groups
				10% closer, and {span(noGroups.map((k) => k.pass_strict))} with no groups. We chose this mark after seeing the scores, so it
				only describes.</Note
			><Note label="Models fitted once"
				>Fitted once to all the children instead of by age band and era, the same models pass more often: {list(
					matched.fitted_once.map((k) => `${k.pass} (${k.label.toLowerCase().replace(', fitted once', '')})`)
				)}. The matched versions above are the fair comparison. Full tables are on <a href={evidence('replication')}>Evidence</a>.</Note
			>
		</p>
	</section>

	<section class="wide step" id="apart" aria-labelledby="apart-h">
		<p class="role">3 of {TOTAL}</p>
		<h2 id="apart-h">A second check narrows it</h2>
		<p class="prose">
			If children came in a few distinct groups, most would pile up at a few spots, with few in between. Our second check gives every
			survey a <strong>bunching score</strong>: how much better its answers fit when children may pile up anywhere along the scales
			than when they must spread in one smooth bell. Higher means more bunched. We score it on the two scales in the map above and
			again on four; the real children score {realBunch2} and {realBunch4}. It is our own measure, so it is judged only against
			simulated surveys.<Note label="How the bunching score is computed"
				>For every survey, refit the scale model, estimate the children's spread on a grid along the scales with no shape assumed (a
				nonparametric maximum likelihood estimate), and take its gain in log-likelihood over a single bell. Yes-or-no answers make
				the estimate somewhat lumpy even for smooth data, which is why smooth surveys score above 0. The four-scale version was added
				after the first results. Bunching takes longer to score than replication, so most kinds have 50 surveys here.</Note
			>
		</p>
		<SeparationPath {matched} />
		<p class="prose">
			Our four groups as fitted bunch far more than the real children: all {four.bunching2?.n} of their surveys score above them on
			two scales, and all {four.bunching4?.n} on four. Smooth models with no groups bunch less: at most one survey in 50 reaches the
			real children on either measure. Between them lie groups that overlap.
		</p>
		<p class="prose">
			Pulled about 10% closer, four groups bunch about as much as the real children on two scales. We chose that distance for that
			reason, so the match there is built in. The two checks we did not use to choose it both hold: on four scales the real children
			sit inside the range of those surveys ({reach(tuned.bunching4)} at or above them), and the surveys replicate much as the real
			children do ({tuned.pass} of 100 pass, and the real children sit mid-range on {word(midRange(tuned))} of the four tests).
		</p>
		<div class="scorecard">
			<table>
				<caption>Which kinds match the real children? A kind matches when the real score falls inside its range.</caption>
				<thead>
					<tr><th scope="col">Kind</th><th scope="col">Bunching, two scales</th><th scope="col">Bunching, four scales</th><th scope="col">Replication</th></tr>
				</thead>
				<tbody>
					<tr>
						<th scope="row">Four groups 10% closer</th>
						<td><span class="ok">Matches</span>, by construction ({reach(tuned.bunching2)} at or above)</td>
						<td><span class="ok">Matches</span> ({reach(tuned.bunching4)} at or above)</td>
						<td><span class="ok">{tuned.pass} of 100 pass</span>; real children mid-range</td>
					</tr>
					<tr>
						<th scope="row">No groups: blurred copy</th>
						<td>{verdict(blurred.bunching2)} ({reach(blurred.bunching2)} at or above)</td>
						<td><span class="ok">Matches</span> ({reach(blurred.bunching4)} at or above)</td>
						<td>{blurred.pass} of 100 pass</td>
					</tr>
					<tr>
						<th scope="row">Smooth models, no groups</th>
						<td>Too smooth (at most {Math.max(...smoothModels.map((k) => k.bunching2?.at_or_above ?? 0))} of 50 at or above)</td>
						<td>Too smooth (at most {Math.max(...smoothModels.map((k) => k.bunching4?.at_or_above ?? 0))} of 50; three scales not run)</td>
						<td>{span(smoothModels.map((k) => k.pass))} of 100 pass</td>
					</tr>
					<tr>
						<th scope="row">Four groups as fitted</th>
						<td>{verdict(four.bunching2)} ({reach(four.bunching2)} at or above)</td>
						<td>{verdict(four.bunching4)} ({reach(four.bunching4)} at or above)</td>
						<td>{four.pass} of 100 pass; most agree more closely than the real children</td>
					</tr>
				</tbody>
			</table>
		</div>
		<p class="prose">
			One model with no groups also matches on four scales: the blurred copy of the real children's own spread. Because it starts from
			the children's own spread, part of that match is built in too, and on two scales it bunches more than they do (all
			{blurred.bunching2?.n} surveys above) and passes replication less often ({blurred.pass} of 100 against {tuned.pass}).<Note
				label="Six and eight groups"
				>Eight groups come close on both measures: a little too smooth on two scales ({reach(eightGroups.bunching2)} at or above the
				real children) and a little too bunched on four ({reach(eightGroups.bunching4)}); {eightGroups.pass} of 100 pass replication.
				Six groups are mostly too smooth on two scales ({reach(sixGroups.bunching2)}) and pass {sixGroups.pass} times. Every simulated
				survey was sorted into four groups, so the number of groups is not settled here.</Note
			><Note label="Why the two can look alike"
				>A model with groups and a model with scales whose spread is lumpy can produce almost the same answers, especially with 18
				yes-or-no questions. Only one lumpy scale model was tried here, and no model with both groups and scales inside each group.</Note
			><Note label="A third check: fit"
				>The fit score (the Bayesian information criterion; lower is better) prefers four scales to any number of groups from 1 to 12,
				and to our four groups by a wide margin.{#if sim.spread_fit?.['2'] && sim.bunch}&nbsp;Letting the spread on those scales be a
					mix of two bells fits better still. The smaller bell holds about one child in {word(Math.round(sim.bunch.n_children / sim.bunch.n_bunch))}:
					children reported with none of ADHD, developmental delay, learning disability, speech disorder or intellectual disability,
					close to half of them with anxiety. Four scales with two bells {Math.round(sim.spread_fit['2']).toLocaleString('en-US')},{/if}
				four scales {Math.round(scalesBic).toLocaleString('en-US')}, eight groups {Math.round(bestGroups.bic).toLocaleString('en-US')} (worse by
				{fitGap}), our four groups {Math.round(fourGroups.bic).toLocaleString('en-US')} (worse by {gapFour}). Fit and bunching need not agree:
				fit compares whole models, and a group model whose groups sit too far apart loses to scales even if groups exist, while
				bunching asks only how lumpy the spread is. Fit only ranks the models it is given. Details on <a href={evidence('fit')}
					>Evidence</a
				>.</Note
			>
		</p>
	</section>

	<section class="wide step" id="meaning" aria-labelledby="meaning-h">
		<p class="role">4 of {TOTAL}</p>
		<h2 id="meaning-h">What it means</h2>
		<p class="prose conclusion">
			Among {n} autistic children in a US national survey, parent-reported co-occurring diagnoses are less bunched than our fitted
			four-group model implies, and more bunched than smooth continuous models almost ever produce. Both hold on a two- and a
			four-scale measure. Four groups pulled about 10% closer together can be tuned to match the two-scale bunching; so tuned, they
			also match on four scales and replicate much as the real children do. Eight groups come close on both measures. A continuous
			model built from the children's own estimated uneven spread matches on four scales but comes out more bunched than the children
			on two. Finding largely the same groups again in new years and age bands, the usual test of subtypes, does not settle the
			question: smooth continuous models pass it about as often as the tuned groups. The evidence leans toward overlapping groups but
			does not rule out unevenly bunched scales.
		</p>
		<p class="prose">
			None of this means autism has no subtypes, or that it has them. What we sorted is a list of diagnoses parents report, and such
			lists may be unable to show subtypes even where they exist. Whatever bunching there is could also come from how diagnoses are
			given: who is evaluated, by whom, and how many diagnoses one visit produces depend on access and money as well as on the child.
		</p>
		<h3>What a label is worth</h3>
		<p class="prose">
			A group label predicted less than counting a child's diagnoses. For the {data.numbers.children_2025.value.toLocaleString(
				'en-US'
			)} children in the 2025 survey, we predicted whether the parent rates the child's autism as severe, whether the child went
			without needed care, and whether they went to an emergency room. On its own the label did clearly worse than the count on
			{word(labelClearlyWorse)} of the three{#if labelHelpsCount.length}, and adding it to the count helped only for {list(
					labelHelpsCount.map((o) => OUTCOME_WORDS[o])
				)}{/if}.<Note label="How prediction was scored"
				>Models were fit on 2016 to 2024 and scored by log loss on the 2025 children, as a percent improvement over a model that knows
				only the number of diagnoses. Ranges are 95% intervals from 200 refits on resampled children. Group label alone: severity
				{pct1(pred('severity', 'class')?.refit_low)} to {pct1(pred('severity', 'class')?.refit_high)}, missed care {pct1(
					pred('forgone_care', 'class')?.refit_low
				)} to {pct1(pred('forgone_care', 'class')?.refit_high)}, emergency visits {pct1(pred('er_visits', 'class')?.refit_low)} to {pct1(
					pred('er_visits', 'class')?.refit_high
				)}. Count and label together, severity: {pct1(pred('severity', 'both')?.refit_low)} to {pct1(pred('severity', 'both')?.refit_high)}.
				None of the models predicts these answers well. Details are on <a href={evidence('outcomes')}>Evidence</a>.</Note
			>
		</p>
		<div class="gains"><GainBars rows={gainRows} /></div>
		<p class="prose">
			The differences between children still matter, wherever the borders fall. One in four children in the group with both kinds of
			diagnoses went without health care they needed in the past year, against about one in thirteen in the group with the fewest.
			Counting diagnoses shows the same rise without any groups:
		</p>
		<CareDots byGroup={care} groupNames={names} byCount={extras.outcomes.forgone_care.by_count} />
		<p class="prose">
			The rise with the count holds inside groups too: in the {names[2]} group, from {list(
				within('Mental health and behavior').map((r) => `${percent(r.share ?? 0)} (${r.count})`)
			)} diagnoses. These rates are not adjusted for insurance or income, and children with more diagnoses need more care, so they
			have more to miss. Still, it is a reason for clinics and insurers to look at access to care for these children, and it needs no
			subtype.
		</p>
		<h3>The four subtypes in the news</h3>
		<p class="prose">
			In 2025 a <a href={LITMAN}>study in Nature Genetics</a> by Litman and colleagues reported four autism subtypes from far richer
			data: detailed questionnaires about each child's traits and development, and genetic tests. Its four are described much like
			ours, from one with social and behavioral challenges to one broadly affected. Split children high and low on two scales and you
			get four corners like these, with or without groups, so the resemblance proves nothing either way.
		</p>
		<p class="prose">
			Their subtypes were checked mainly by refitting on half the children and by replication in a second group of children, the
			kinds of test that pass here without groups. They compared their results with shuffled data, which has neither groups nor
			scales, but not with children on scales. Their genetic differences between subtypes are evidence of a kind we have nothing
			like, and we did not reanalyze their data. Running their checks against simulated children on scales, matched to their data,
			would test the part of their case that this page questions.
		</p>
		<h3>What to do with this</h3>
		<p class="prose">
			For autistic readers and families: this study is about what parents told a survey, and no autistic person helped shape it. A
			group on this page summarizes a list of diagnoses; it is not a kind of person. Research that sorts autistic people into types
			should show that its types would not appear just as neatly among people who vary by degree, and it should ask autistic people
			what the sorting is for.
		</p>
		<p class="prose">
			For researchers: before reading a passed test as support for subtypes, run the same test on surveys simulated with no groups,
			matched to the real data, and report both. <a href={evidence('recipe')}>The recipe</a> and every number are on the Evidence page.
		</p>
		<p class="prose">
			For clinicians: a group describes a child's reported diagnoses. With groups that overlap this much, it is a description and
			cannot classify the child.
		</p>
		<p class="prose ending">
			And for the parent of a child with ADHD and anxiety: nothing here can tell you which group your child is in, because for
			children like yours the answer depends on which other families answered the survey. What does not change are your child's
			diagnoses and needs, and the support that fits them. If someone offers your child a subtype, it is fair to ask what it changes
			about that support.
		</p>
		<p class="prose handoff">
			<a href={resolve('evidence/')}>See the evidence</a> for every test, the literature behind it and what it cannot show, or
			<a href={resolve('explore/')}>explore the data</a> yourself.
		</p>
	</section>
</article>

<style>
	.standfirst {
		font-family: var(--serif);
		font-size: var(--step-1);
		line-height: 1.4;
		max-width: 44rem;
		margin: 0.75rem 0 1.25rem;
	}
	.lede {
		max-width: 44rem;
		margin: 0 0 1.25rem;
	}
	.scorecard {
		max-width: 60rem;
		overflow-x: auto;
		margin: 1.25rem 0;
		font-size: var(--step--1);
	}
	.scorecard table {
		border-collapse: collapse;
		width: 100%;
	}
	.scorecard caption {
		text-align: left;
		font-weight: 600;
		margin-bottom: 0.5rem;
	}
	.scorecard th,
	.scorecard td {
		text-align: left;
		vertical-align: top;
		padding: 0.45rem 0.75rem 0.45rem 0;
		border-bottom: 1px solid var(--rule);
	}
	.ok {
		font-weight: 600;
	}
	.conclusion {
		font-size: var(--step-1);
		line-height: 1.5;
	}
	.opening {
		padding-block: clamp(2rem, 5vw, 3.5rem) 1.5rem;
	}
	.opening h1 {
		max-width: 60rem;
		font-size: clamp(1.7rem, 3.6vw, 2.6rem);
		line-height: 1.15;
	}
	.byline {
		margin: 0.75rem 0 1.25rem;
		font-size: var(--step--1);
		color: var(--ink-2);
		max-width: 46rem;
	}
	.step {
		padding-block: 3rem 1rem;
		scroll-margin-top: 3.5rem;
	}
	.role {
		margin: 0 0 0.25rem;
		font-size: var(--step--1);
		font-weight: 600;
		color: var(--ink-2);
	}
	.look {
		margin-block: 1.5rem 1rem;
		max-width: 44rem;
		padding-left: 0.9rem;
		border-left: 3px solid var(--rule);
		font-size: var(--step--1);
		color: var(--ink);
	}
	.example {
		margin-block: 1.5rem;
		padding: 1.25rem 0;
		border-block: 1px solid var(--rule);
	}
	.caption,
	.loading {
		font-size: var(--step--1);
		color: var(--ink-2);
	}
	.caption {
		margin-top: 0.75rem;
		max-width: 48rem;
	}
	.defs li + li {
		margin-top: 0.4rem;
	}
	.gains {
		max-width: 34rem;
		margin: 1.25rem 0 0.5rem;
	}
	h3 {
		margin-top: 2.5rem;
	}
	.ending {
		font-size: var(--step-1);
		line-height: 1.5;
	}
	.handoff {
		margin-top: 1.5rem;
		font-weight: 600;
	}
</style>
