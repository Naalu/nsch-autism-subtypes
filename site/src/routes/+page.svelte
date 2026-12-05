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
	import FitStrips from '#lib/components/FitStrips.svelte';
	import { loadData, type Bunching, type Children, type MatchedKind, type Profiles } from '#lib/data.ts';
	import { kindOf, lowestOf, matchedRows, mixtureRows } from '#lib/evidence.ts';
	import { resolve } from '$app/paths';
	import { percent } from '#lib/groups.ts';

	let { data } = $props();

	const REPO = 'https://github.com/Naalu/nsch-autism-subtypes';
	const LITMAN = 'https://doi.org/10.1038/s41588-025-02224-z';
	const STEINLEY = 'https://doi.org/10.1037/1082-989X.9.3.386';
	const TOTAL = 5;
	const evidence = (anchor: string) => `${resolve('evidence/')}#${anchor}`;

	const steps = [
		{ id: 'child', label: 'One child, two labels' },
		{ id: 'tests', label: 'Replication passes without groups' },
		{ id: 'apart', label: 'Bunching cannot decide' },
		{ id: 'fit', label: 'The fit score tells them apart' },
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
	const bellsApart = $derived(kind('gap_1_4'));
	// The four unmoved models without groups; the bells moved apart are a tuned setting, shown beside them.
	const noGroups = $derived(matched.kinds.filter((k) => k.family === 'scales' && k.scores && k.key !== 'gap_1_4'));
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
	// The kinds compared on this page (the separation path's intermediate settings aside).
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
	const youngerAbove = $derived(STRIP_ROWS.map((r) => kind(r.key).above_real[YOUNGER]));
	const midRange = (k: MatchedKind) => Object.values(k.above_real).filter((a) => a >= 20 && a <= 80).length;
	const WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
	const word = (k: number) => WORDS[k] ?? String(k);
	const list = (xs: (string | number)[]) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`);
	const span = (xs: number[]) => (Math.min(...xs) === Math.max(...xs) ? `${Math.min(...xs)}` : `${Math.min(...xs)} to ${Math.max(...xs)}`);
	const range = (b: Bunching | null) => (b ? `${Math.round(b.low)} to ${Math.round(b.high)}` : 'not run');
	const reach = (b: Bunching | null) => (b ? `${b.at_or_above} of ${b.n}` : '');

	// Second round: the stability rule chooses K inside each survey (step 15 --select-k), and the fit score under known truth (step 26).
	const chooseK = (key: string) => matched.select_k.find((r) => r.key === key)!;
	const NO_GROUP_KEYS = ['two_bells', 'smooth_bell', 'three_scales', 'blurred_copy'];
	const noGroupEnd = $derived(NO_GROUP_KEYS.map((k) => chooseK(k).chose_four_and_pass));
	const noGroupFour = $derived(NO_GROUP_KEYS.map((k) => chooseK(k).chose_four));
	const fit = $derived(matched.fit!);
	const mixture = $derived(mixtureRows(data.evidence.mixture));
	const gen = (key: string) => fit.generators[key];
	const whole = (v: number) => `${v > 0 ? '+' : v < 0 ? '\u2212' : ''}${Math.abs(Math.round(v)).toLocaleString('en-US')}`;
	const FIT_ROWS = [
		{ key: 'groups', name: 'Four groups as fitted', family: 'groups' },
		{ key: 'tuned', name: 'Four groups 10% closer', family: 'groups' },
		{ key: 'eight', name: 'Eight groups as fitted', family: 'groups' },
		{ key: 'twobells', name: 'No groups: two bells', family: 'scales' },
		{ key: 'bell', name: 'No groups: smooth bell', family: 'scales' }
	] as const;
	// Surveys of a kind whose every test reaches a mark, from the rounded per-survey scores the chart draws.
	const passAt = (k: MatchedKind, mark: number) => {
		const scores = Object.values(k.scores ?? {});
		return scores.length ? scores[0].filter((_, i) => scores.every((test) => test[i] >= mark)).length : 0;
	};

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
	const labelHelpsCount = $derived(OUTCOMES.filter((o) => (pred(o, 'both')?.refit_low ?? 0) > 0));
	const pct1 = (v: number | undefined) => (v === undefined ? '' : `${v > 0 ? '+' : ''}${v.toFixed(1)}%`);
	const OUTCOME_WORDS: Record<string, string> = { severity: 'severity', forgone_care: 'missed care', er_visits: 'emergency visits' };

	// Missed care by number of diagnoses inside each group (step 24).
	const within = (group: string) => (sim.care_within ?? []).filter((r) => r.group === group && r.share !== null);
	const share = (key: string) => percent(data.numbers[key].value);
	const unsure = $derived(percent(data.numbers.share_best_fit_below_80.value));
	const care = $derived(extras.outcomes.forgone_care.by_group);
	const sampleShare = (characteristic: string, level: string, group: string) => {
		const row = sim.sample?.find((r) => r.characteristic === characteristic && r.level === level && r.group === group);
		return row ? percent(row.share) : '';
	};
	// Groups in which missed care rises at every step of the count, among steps with children in them.
	const rising = $derived(
		['Fewer reported diagnoses', 'Developmental and language', 'Mental health and behavior', 'Both kinds'].filter((g) => {
			const rates = within(g).map((r) => r.share ?? 0);
			return rates.every((v, i) => i === 0 || v > rates[i - 1]);
		}).length
	);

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
		<h1>Studies sort autistic children into subtypes and find the same ones again in new data. Does that show the subtypes exist?</h1>
		<p class="standfirst">
			Not by itself. In this survey, a common test for autism subtypes also passed when there were no subtypes, so passing it does
			not prove they exist. The same question applies to any clustering. In this
			survey, the other diagnoses of autistic children are better described by a few scales, on which children differ by degree,
			than by the usual kind of group. These scales describe co-occurring diagnoses. They do not describe autism itself or how a
			child is doing.
		</p>
		<p class="lede">
			In 2025 a widely reported study in Nature Genetics announced four subtypes of autism. We did not test that study: it used
			different information and has genetic evidence this survey cannot speak to, so nothing here says whether its four subtypes
			are real. We tested the check that subtype studies lean on most, replication:
			build the groups again from other children and see whether they come back. We sorted {n} autistic children by the other
			diagnoses their parents reported, such as ADHD and anxiety, and our four groups came back. 
			So did {span(noGroupPass)} of every 100 surveys we simulated with no groups, depending on the no-group model. Two other checks did not settle it either. A
			standard fit score did: checked the same way, it could tell scales from the usual kind of group, and it favored scales.
			That argues against latent classes, groups in which a child's diagnoses are unrelated once you know the group. Groups whose
			members also differ by degree were not tested.
		</p>
		<p class="lede">
			This matters to autistic people and their families. A subtype label could affect which services a child is offered, what
			insurance covers and where research money goes, and a label that ranks children by how much has been diagnosed can bring
			back functioning labels under a new name. A position on a scale or a count of diagnoses can be misused the same way; we
			report them to describe the data, not to score children.
		</p>
		<p class="byline">
			By Chris Reger and Haley Berger, graduate students at Northern Arizona University, for a course on finding groups in data. A class project, not peer reviewed. An autistic adult read the site and paper before they were finished and commented on language and framing; no autistic person helped design the study. <a href={resolve('evidence/')}>Evidence</a>,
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
			patterns of diagnoses, which groups might or might not reflect. What we sorted is the list of other diagnoses a parent reports for an
			autistic child; autism itself was not sorted. We named our groups after the diagnoses common in each: {names[0]}
			({share('weighted_share_fewer')} of autistic children in the US), {names[1]} ({share('weighted_share_developmental')}),
			{names[2]} ({share('weighted_share_mental_health')}) and {names[3]} ({share('weighted_share_both')}).<Note label="About the shares"
				>The models are fit without the survey's weights and describe the surveyed children. The shares and the care rates in step 5
				use the weights, so they estimate all US autistic children aged 6 to 17 whose parent reports a current diagnosis. The shares
				round to 101%. We use four groups because four was the largest number whose groups all came back when the children were
				resampled. Among models with groups, the fit score prefers eight.</Note
			>
		</p>
		<p class="prose">
			Three cautions about those names. Fewer reported diagnoses does not mean fewer needs: some children in that group may simply
			not have been evaluated (step 5). The {names[2]} group follows the survey's items, which set ADHD beside what the survey calls
			“behavior problems”; ADHD is not a behavior problem or an add-on to autism, and because the survey records it as one yes or
			no, it cannot tell an inattentive child from a hyperactive one whose ADHD gets read as behavior. And every item is a
			diagnosis, so this data records what has been diagnosed, not who a child is or what they are good at.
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
			little. The sorting is less than 80% sure about {unsure} of all the children{#if copy}, about as often as in one simulated survey
				with four groups built in ({percent(copy.labels.four_types.unsure_share)}) and one without ({percent(copy.labels.no_types.unsure_share)}),
				so this alone says nothing about types{/if}.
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
				child only roughly, so each dot is one random draw of where a child's answers could sit, and children with identical answers
				land in different places. Paler dots are children the sorting is less than 80% sure about.
			</p>
		{:else if failure}
			<p role="alert">The map could not load. {failure} Reloading the page usually fixes this.</p>
		{:else}
			<p class="loading">Loading the {n} children.</p>
		{/if}
		<p class="prose">
			A label that changes when nothing about the child has changed is a poor basis for deciding what a child needs. But borders
			like this one appear in any sorting, even when diagnoses do fall into types, so a flipping label cannot tell us whether types
			exist.{#if copy}
				{' '}In one simulated survey with four groups built in (step 2 explains these), the same answers kept their usual group in
				{copy.labels.four_types.row_stays} of {copy.labels.four_types.resamples} redraws, and in one with no groups in {copy.labels.no_types
					.row_stays}; the real children's label flips more often than either.{/if} Telling types from no types takes tests, starting
			with the one subtype studies treat as their strongest.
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
			Then we simulated surveys, {four.surveys} of each kind. Each holds simulated answers for {n} children, each row keeping a real child's age band and survey year, with answers drawn from a model fitted to the real children of that age band and survey era. The kinds differ only in the model the answers come from:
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
				<strong>No groups (scales)</strong>: every child has more or less of a few tendencies, such as one toward developmental and
				language diagnoses and one toward mental health and behavior diagnoses, the way people vary in height without being either
				tall or short. We built four versions: a smooth bell on four scales, a smooth bell on three, a mix of two bells on four, and a
				blurred copy of the real children's own spread.
			</li>
			<li>
				<strong>About two bells</strong>: it fits a little better than one bell, by less than two fits of one bell differ. We added it after seeing our first results. Its smaller bell holds
				about one child in {sim.bunch ? word(Math.round(sim.bunch.n_children / sim.bunch.n_bunch)) : 'eight'}, mostly children
				reported with few developmental diagnoses. Some readers will call that a small group. Children in it still differ only by
				degree along the scales, so we count it with the models without groups and show the smooth bells beside it.<Note
					label="How"
					>Four scales fit best among scale models. The blurred copy starts from the spread estimated from the real children and
					blurs it. We fixed the pass mark and the four tests before fitting; the two-bell model, the blurred copy and the sweep of
					distances below were added after the first results.</Note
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
			Real studies also choose how many groups to keep, and so far every survey was sorted into four. So we ran the whole pipeline in
			every survey: choose the number of groups by the same stability rule we used on the real children, then run the four tests.
			Surveys with our four groups chose four every time, and {chooseK('four_groups').chose_four_and_pass} of 100 ended as the real
			children did, with four stable groups that pass ({chooseK('sep_0_9').chose_four_and_pass} with the groups 10% closer). Without
			groups the rule chose four in {span(noGroupFour)} of 100 and otherwise mostly five or six, and {span(noGroupEnd)} of 100 ended
			like the real children. That widens the gap between groups and no groups without closing it.<Note label="About these runs"
				>The rule kept the largest number of groups at which every group comes back when the children are resampled, trying 2 upward
				and stopping after two failures in a row, with 50 resamples per number instead of the 200 used on the real children. For
				these runs the models behind the scale surveys were refitted on other hardware, so their surveys differ slightly from the ones
				above: passing all four tests, {list(NO_GROUP_KEYS.map((k) => `${chooseK(k).rerun_pass} (${kind(k).pass} before)`))}. Tables
				on <a href={evidence('choose-k')}>Evidence</a>.</Note
			>
		</p>
		<p class="prose">
			Where the real children land says one more thing. On the test of the children aged 6 to 11, {four.above_real[YOUNGER]} of 100
			surveys with our four groups as fitted agree more closely than the real children, and on the test across survey years
			{four.above_real['held-out years']}: our own groups should replicate better than the real children's do. Slide the pass mark
			up and surveys without groups can even pass more often: at 0.80, {passAt(twoBells, 0.8)} of 100 with two bells pass, against
			{passAt(four, 0.8)} with our four groups, because a smooth spread gives a sorting one clear best answer.<Note
				label="More on where the real children land"
				>On the ages 6 to 11 test, most surveys of every kind compared on this page agree more closely than the real children
				({span(youngerAbove)} of 100), so none of these models fully captures how the two age bands differ. At {STRICT}, just above
				the real children's lowest score of {realLowest.toFixed(3)}, {four.pass_strict} surveys with the four groups as fitted still
				pass, {tuned.pass_strict} with the groups 10% closer, and {span(noGroups.map((k) => k.pass_strict))} with no groups; we chose
				this mark after seeing the scores. Fitted once to all the children instead of by age band and era, the same models pass more
				often: {list(matched.fitted_once.map((k) => `${k.pass} (${k.label.toLowerCase().replace(', fitted once', '')})`))}. Full tables
				are on <a href={evidence('replication')}>Evidence</a>.</Note
			>
		</p>
	</section>

	<section class="wide step" id="apart" aria-labelledby="apart-h">
		<p class="role">3 of {TOTAL}</p>
		<h2 id="apart-h">Bunching cannot decide</h2>
		<p class="prose">
			If the diagnoses fell into a few distinct groups, most children's positions would cluster at a few spots, with few in between. If they varied smoothly,
			they would spread out the way heights do. Our second check gives every survey a <strong>bunching score</strong>: fit the
			scales twice, once forcing the children into one smooth bell and once letting the positions cluster anywhere, and score how much the
			free version gains. Higher means more bunched. We score it on the two scales in the map above and again on four. It is our own
			measure, so it means something only next to simulated surveys: the real children score {realBunch2} on two scales, where our
			four groups score {range(four.bunching2)} and the smooth bell {range(smooth.bunching2)}.<Note
				label="How the bunching score is computed"
				>For every survey, refit the scale model, estimate the children's spread on a grid along the scales with no shape assumed (a
				nonparametric maximum likelihood estimate), and take its gain in log-likelihood over a single bell. Yes-or-no answers make the
				estimate somewhat lumpy even for smooth data, which is why smooth surveys score above 0. The four-scale version, and the rule
				for a match, were set after the first results. Bunching takes longer to score than replication, so most kinds have 50 surveys
				here.</Note
			>
		</p>
		<p class="look">
			What to look for: across, how bunched each kind of survey is; up, how often it passes replication. The navy path is our four
			groups pulled toward each other. Where it crosses the black line, at the real children's bunching, it passes about as often as
			the kinds without groups. Every survey's score on both measures is on <a href={evidence('bunching')}>Evidence</a>.
		</p>
		<SeparationPath {matched} />
		<p class="prose">
			Our four groups as fitted bunch far more than the real children: every one of their surveys scores above them, on both
			measures. The smooth models bunch less: at most one survey in 50 reaches the real children. Between them, groups that overlap
			match. Pulled about 10% closer, four groups bunch like the real children on two scales. We chose that distance for that
			reason, so that match is built in. The two checks we did not use to choose it both hold: on four scales {reach(tuned.bunching4)}
			surveys score at or above the real children, and {tuned.pass} of 100 pass replication, with the real children mid-range on
			{word(midRange(tuned))} of the four tests.
		</p>
		<p class="prose">
			A picture with no groups can be tuned the same way. Move the two bells of the two-bell model 40% further apart and they match
			on both measures ({reach(bellsApart.bunching2)} and {reach(bellsApart.bunching4)} surveys at or above the real children), and
			{bellsApart.pass} of 100 pass replication. We chose that distance after trying several, so both matches are built in.<Note
				label="The bell sweep"
				>The two bells' centers move apart around their shared middle; every slope and both shares stay as fitted. At 1.3 times the
				fitted distance the bells match on two scales and stay slightly too smooth on four; at 1.5 they bunch too much on two; at 2
				they bunch too much on both. Full table on <a href={evidence('bunching')}>Evidence</a>.</Note
			>
		</p>
		<p class="prose">
			Three other kinds each match on one measure and miss on the other. Eight groups match on two scales and bunch too much on
			four; six groups match on four scales and bunch too little on two. The blurred copy of the real children's own spread matches
			on four scales and bunches too much on two; it starts from the children's own spread, so part of that match is built in. So
			bunching shows that the children are spread unevenly, and cannot say whether that unevenness is a few overlapping groups or
			scales filled unevenly. With 18 yes-or-no questions the two can produce almost the same answers.
		</p>
	</section>

	<section class="wide step" id="fit" aria-labelledby="fit-h">
		<p class="role">4 of {TOTAL}</p>
		<h2 id="fit-h">The fit score tells them apart</h2>
		<p class="prose">
			The standard fit score (the Bayesian information criterion) asks how well a whole model accounts for every child's answers,
			with a penalty for its size. Two fits of the same model can differ by a few dozen points, so only gaps in the hundreds matter here. It prefers four scales to any number of
			groups from 1 to 12: our four groups by {gapFour} points, and eight groups, the best number, by {fitGap}. A score that always
			prefers scales would mean little, so we checked it like the others. We built 50 surveys from each of five models and fitted
			four scales, four groups and eight groups to every survey and to the real children with the same settings.
		</p>
		<p class="look">
			What to look for: each mark is one simulated survey. Left of the dotted zero line, groups fit better; right of it, scales fit
			better. The black line is the real children.
		</p>
		<FitStrips {fit} rows={[...FIT_ROWS]} />
		<p class="prose">
			Surveys built from four groups, as fitted or 10% closer, favor four groups every time. Surveys built from eight groups put
			eight groups and four scales close together. Only surveys without groups favor scales by as much as the real children do:
			{whole(fit.real.four)} points over four groups, and {whole(fit.real.eight)} over eight, which is beyond every survey with
			groups and a little short of every survey without.<Note label="The fit scores"
				>Lower is better.{#if sim.spread_fit?.['2']}&nbsp;Four scales with two bells {Math.round(sim.spread_fit['2']).toLocaleString('en-US')},{/if}
				four scales {Math.round(scalesBic).toLocaleString('en-US')}, eight groups {Math.round(bestGroups.bic).toLocaleString('en-US')},
				our four groups {Math.round(fourGroups.bic).toLocaleString('en-US')}. Four scales also reach a higher likelihood than eight groups
				with fewer parameters, so their lead is not only the penalty for size. For these surveys each model was fitted once to all
				the children, not by age band and era as in steps 2 and 3. Details on <a href={evidence('fit-calibration')}>Evidence</a>.</Note
			>
		</p>
		<p class="prose">
			What this argues against is the kind of group a latent class model describes: children in a group share a chance of each diagnosis,
			and nothing else links their diagnoses. That is the model subtype studies use, but not the only possible kind of group. Groups
			whose children still differ by degree were fitted once but not put through the simulated checks, and there are hints of one: a second group laid on top of the two
			scales raises the log-likelihood by {mixture.gain.real.toFixed(0)}, more than in any of our earlier surveys without groups, though it moves
			the fit score by only 7. The two-bell
			model points the same way. Its smaller bell, about one child in eight with almost no developmental, learning or attention
			diagnoses and often anxiety, could be read as a small group, as an uneven spread, or as parents answering no to most of the
			list.
		</p>
	</section>

	<section class="wide step" id="meaning" aria-labelledby="meaning-h">
		<p class="role">5 of {TOTAL}</p>
		<h2 id="meaning-h">What it means</h2>
		<p class="prose conclusion">
			Replication, the usual test for subtypes, passes with or without groups, and so does a check of how tightly children bunch.
			The fit score can tell scales from the usual kind of group, and it favors scales: among the models we tried, these diagnoses
			are better described as a few continuous scales, perhaps with one small group on them, than as latent classes, groups in which a
			child's diagnoses are unrelated once you know the group. Groups whose members also differ by degree remain untested.
		</p>
				<p class="prose">
			None of this means autism has no subtypes, or that it has them. What we sorted is a list of diagnoses parents report, and such
			lists may be unable to show subtypes even where they exist.
		</p>
		<h3>What a label is worth</h3>
		<p class="prose">
			On its own, a group label predicted no better than a count of a child's diagnoses, and worse for emergency visits. For the
			{data.numbers.children_2025.value.toLocaleString('en-US')} children in the 2025 survey, we predicted whether the parent rates
			the child's autism as severe, whether the child went without needed care, and whether they went to an emergency room. Added to
			the count, the label helped only for {list(labelHelpsCount.map((o) => OUTCOME_WORDS[o]))}, and two scale positions did as well
			there. None of these descriptions predicts the answers well.<Note label="How prediction was scored"
				>Models were fit on 2016 to 2024 and scored by log loss on the 2025 children, as a percent improvement over a model that knows
				only the number of diagnoses. The lines on the bars are 95% intervals from 200 refits on resampled children. The sorting's
				probabilities for each group, which keep how sure it is, did better than the hard label for severity ({pct1(
					pred('severity', 'class probabilities')?.improvement
				)}) but not for the other two. Details are on <a href={evidence('outcomes')}>Evidence</a>.</Note
			>
		</p>
		<div class="gains"><GainBars rows={gainRows} /></div>
		<p class="prose">
			The differences between children still matter, wherever the borders fall. {percent(care[3].share)} of children in the group
			with both kinds of diagnoses went without health care they needed in the past year, against {percent(care[0].share)} in the
			group with the fewest. Counting diagnoses shows the same rise without any groups:
		</p>
		<CareDots byGroup={care} groupNames={names} byCount={extras.outcomes.forgone_care.by_count} />
		<p class="prose">
			The rise with the count holds inside {word(rising)} of the four groups, most steeply in the {names[2]} group, where the intervals still overlap: {list(
				within('Mental health and behavior').map((r) => `${percent(r.share ?? 0)} (${r.count})`)
			)} diagnoses. These rates are not adjusted for insurance or income, and children with more diagnoses are referred for more care, so they
			have more to miss. Still, it is a reason for clinics and insurers to look at access to care for these children, and it needs no
			subtype.
		</p>
		<h3>The groups may track who gets evaluated</h3>
		<p class="prose">
			Whatever bunching there is could also come from how diagnoses are given: who is evaluated, by whom, and how many diagnoses one visit produces depend on access and money as well as on the child.
			The groups differ in these ways. In the {names[2]} group, {sampleShare('Race and ethnicity', 'White, non-Hispanic', 'Mental health and behavior')}
			of children are White and {sampleShare('Health insurance', 'Private only', 'Mental health and behavior')} privately insured (against
			{sampleShare('Race and ethnicity', 'White, non-Hispanic', 'All children')} and {sampleShare('Health insurance', 'Private only', 'All children')}
			of all the children); in the {names[1]} group, {sampleShare('Race and ethnicity', 'Black, non-Hispanic', 'Developmental and language')}
			are Black (against {sampleShare('Race and ethnicity', 'Black, non-Hispanic', 'All children')}) and {sampleShare('Health insurance', 'Public only', 'Developmental and language')}
			have only public insurance (against {sampleShare('Health insurance', 'Public only', 'All children')}).<Note label="About these shares"
				>Weighted to US autistic children aged 6 to 17. The full table, with income, is on <a href={evidence('sample')}>Evidence</a>.</Note
			>
		</p>
		<h3>Who and what is missing</h3>
		<p class="prose">
			Parents answered for children aged 6 to 17, so there is no self-report here and there are no adults; someone diagnosed late
			in life would not appear in this survey at all. Sleep, gut and feeding problems, which shape daily life for many autistic
			people, are not among the 18 items. {percent(extras.group_ages.all.share_boys)} of the children are boys, and girls are a
			larger share of the {names[2]} group ({percent(1 - extras.group_ages.by_group[2].share_boys)}) than of all the children
			({percent(1 - extras.group_ages.all.share_boys)}), which may reflect who gets which diagnosis and when. And “severe” is the
			parent's rating, which can reflect how hard things are around a child as much as the child.
		</p>
		<h3>The four subtypes in the news</h3>
		<p class="prose">
			In 2025 a <a href={LITMAN}>study in Nature Genetics</a> by Litman and colleagues reported four autism subtypes from far richer
			data: detailed questionnaires about each child's traits and development, and genetic tests. Its four are described much like
			ours, from one it calls “Social/Behavioral Challenges” to one it calls “Broadly Affected” (the study's own names). Split children high and low on two scales and you
			get four corners like these, with or without groups, so the resemblance proves nothing either way.
		</p>
		<p class="prose">
			Their subtypes were checked mainly by refitting on half the children and by replication in a second group of children, the
			kinds of test that pass here without groups. They compared their results with shuffled data, which has neither groups nor
			scales, but not with children on scales. Their genetic differences between subtypes are evidence of a kind we have nothing
			like, and we did not reanalyze their data. Running their checks against simulated surveys with scales and no groups, matched to their data,
			would test the part of their case that this page questions.
		</p>
		<h3>What to do with this</h3>
		<p class="prose">
			For autistic readers and families: this study is about what parents told a survey. No autistic person helped design it; an autistic adult read it before it was finished and commented on language and framing. A
			group on this page summarizes a list of diagnoses; it is not a kind of person. That holds if you are the one being described: an autistic teen or adult with ADHD or anxiety is not summed up by a list of what was diagnosed, and this survey had no way to hear from you directly. Research that sorts autistic people into types
			should show that its types would not appear just as neatly among people who vary by degree, and it should ask autistic people
			what the sorting is for.
		</p>
		<p class="prose">
			For researchers: before reading a passed test as support for subtypes, run the same test on surveys simulated with no groups,
			matched to the real data, and report both. <a href={evidence('recipe')}>The recipe</a> and every number are on the Evidence page.
		</p>
		<p class="prose">
			For clinicians: a group describes a child's reported diagnoses. It cannot classify the child, and a count of diagnoses
			predicts as well.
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
