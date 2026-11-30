<script lang="ts">
	import { onMount } from 'svelte';
	import ChecksChart from '#lib/components/ChecksChart.svelte';
	import ChildMap from '#lib/components/ChildMap.svelte';
	import FlipReplay from '#lib/components/FlipReplay.svelte';
	import KindStrip from '#lib/components/KindStrip.svelte';
	import Note from '#lib/components/Note.svelte';
	import ProbabilityBar from '#lib/components/ProbabilityBar.svelte';
	import ProfileRow from '#lib/components/ProfileRow.svelte';
	import SortedPanels from '#lib/components/SortedPanels.svelte';
	import StoryGuide from '#lib/components/StoryGuide.svelte';
	import VerdictRuler, { type Zone } from '#lib/components/VerdictRuler.svelte';
	import { loadData, type Children, type Profiles } from '#lib/data.ts';
	import { improvementOverCount, lowestBySet, realBeats, simulationRows } from '#lib/evidence.ts';
	import { resolve } from '$app/paths';
	import { percent, WORLD } from '#lib/groups.ts';

	let { data } = $props();

	const REPO = 'https://github.com/Naalu/nsch-autism-subtypes';
	const LITMAN = 'https://doi.org/10.1038/s41588-025-02224-z';
	const STEINLEY = 'https://doi.org/10.1037/1082-989X.9.3.386';
	const TOTAL = 5;
	const evidence = (anchor: string) => `${resolve('evidence/')}#${anchor}`;

	const steps = [
		{ id: 'child', label: 'One child, two labels' },
		{ id: 'looking', label: 'Pictures cannot settle it' },
		{ id: 'tests', label: 'The usual test passes without types' },
		{ id: 'apart', label: 'What tells them apart' },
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

	// The replication checks against the story's main simulation with no types.
	const MARK = $derived(sim.pass_mark);
	const rows = $derived(simulationRows(sim));
	const lowest = $derived({ none: lowestBySet(sim, sim.main), types: lowestBySet(sim, sim.types_main) });
	const sets = $derived(sim.kinds[sim.main].sets);
	const typeSets = $derived(sim.kinds[sim.types_main].sets);
	const passAll = (values: number[], mark: number) => values.filter((v) => v >= mark).length;
	const kindPass = (kind: string) => passAll(lowestBySet(sim, kind), MARK);
	const noTypesPass = $derived(passAll(lowest.none, MARK));
	// The realism ladder: simpler simulations with no types first, the story's own last.
	const ladder = $derived(
		sim.main === 'no_types_age_year' && sim.kinds.no_types_two_scales && sim.kinds.no_types_four_scales
			? { two: kindPass('no_types_two_scales'), four: kindPass('no_types_four_scales') }
			: null
	);
	const realLowest = $derived(Math.min(...rows.map((r) => r.real)));
	const stillPassKind = (kind: string) => passAll(lowestBySet(sim, kind), realLowest + 0.0005);
	const WORDS = ['no', 'one', 'two', 'three', 'four'];
	const word = (k: number) => WORDS[k] ?? String(k);
	const list = (xs: (string | number)[]) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`);

	// Where the real children rank in each world: no types, four types, and eight overlapping types when that run is in.
	const eight = $derived(Boolean(sim.kinds.eight_types_age_year));
	const worlds = $derived(
		[
			{ key: sim.types_main, label: 'Four types like ours', short: 'with four types' },
			{ key: 'eight_types_age_year', label: 'Many overlapping types (eight)', short: 'with eight types' },
			{ key: sim.main, label: 'Scales', short: 'with scales' }
		]
			.filter((w) => sim.kinds[w.key])
			.map((w) => ({ ...w, sets: sim.kinds[w.key].sets, pass: kindPass(w.key), beats: realBeats(sim, w.key) }))
	);

	// How the followed answers and the unsure share behave in each world (step 19).
	const copy = $derived(sim.copy);

	// Lumpiness on the picture's two scales, for every kind of simulated set.
	const lumpy = (key: string) => (extras.lumpiness[key] as number[] | undefined) ?? [];
	const shape = (kind: string) => data.evidence.shape.filter((r) => r.data === kind).map((r) => r.improvement);
	const noTypesLumpy = $derived(lumpy('four_scales'));
	// Four types: the age-and-era version when that run is in, else types fitted to everyone.
	const typesLumpy = $derived(sim.lumpy_matched && sim.lumpy_types?.['4 types'] ? sim.lumpy_types['4 types'] : shape('classes'));
	const manyLumpy = (j: number) => sim.lumpy_types?.[`${j} types`] ?? [];
	const realLumpy = $derived(extras.lumpiness.real);
	const range = (values: number[]) => `${Math.round(Math.min(...values))} to ${Math.round(Math.max(...values))}`;
	// Scales with a smooth bell: the version that changes with age and era when that run is in.
	const bellLumpy = $derived(sim.lumpy_scales ?? noTypesLumpy);
	const bellReach = $derived(bellLumpy.filter((v) => v >= realLumpy).length);
	const kinds = $derived(
		[
			{ label: 'Four types like ours', values: typesLumpy, color: WORLD.types, square: true },
			{ label: 'Six overlapping types', values: manyLumpy(6), color: WORLD.types, square: true },
			{ label: 'Eight overlapping types', values: manyLumpy(8), color: WORLD.types, square: true },
			{ label: 'Scales, smooth bell', values: bellLumpy, color: WORLD.scales }
		].filter((k) => k.values.length > 0)
	);
	const direct = $derived(sim.direct);

	// Fit: four scales against the best number of groups.
	const scalesBic = $derived(extras.scales_bic['4']);
	const groupFits = $derived(data.evidence.model_comparison.filter((m) => m.family === 'latent class'));
	const bestGroups = $derived(groupFits.reduce((a, b) => (b.bic < a.bic ? b : a)));
	const fitGap = $derived(Math.round(bestGroups.bic - scalesBic).toLocaleString('en-US'));

	// Prediction on the 2025 children, against a count of diagnoses.
	const OUTCOMES = ['severity', 'forgone_care', 'er_visits'];
	const predicted = $derived(
		OUTCOMES.map((o) => {
			const found = improvementOverCount(data.outcomes.heldout_2025, o);
			const of = (m: string) => found.find((r) => r.model === m)!.percent;
			return { group: of('class'), scales: of('factor scores') };
		})
	);
	const groupWorse = $derived(predicted.filter((p) => p.group < 0).length);
	const groupBest = $derived(Math.max(...predicted.map((p) => p.group)));
	const scalesBetter = $derived(predicted.filter((p) => p.scales > p.group).length);

	// The ruler: the four ways the children could be, narrowed by each check in turn.
	const ZONES = ['Four types like ours', 'Many overlapping types', 'Scales, unevenly filled', 'Scales, smooth bell'];
	const passText = (kind: string) => (sim.kinds[kind] ? `${kindPass(kind)} of ${sim.kinds[kind].sets} surveys pass` : 'Not simulated');
	const zonesReplication: Zone[] = $derived([
		{ label: ZONES[0], open: true, note: passText(sim.types_main) },
		{ label: ZONES[1], open: true, note: eight ? `${passText('eight_types_age_year')} (eight types)` : 'Not simulated' },
		{ label: ZONES[2], open: true, note: 'Not simulated; nothing here rules it out' },
		{ label: ZONES[3], open: true, note: passText(sim.main) }
	]);
	const blurredReach = $derived(direct ? direct.smooth.filter((x) => x >= direct.real).length : 0);
	const zonesClumping: Zone[] = $derived([
		{ label: ZONES[0], open: false, note: `Clumping ${range(typesLumpy)}, far above the real ${Math.round(realLumpy)}` },
		{ label: ZONES[1], open: true, note: `Clumping ${range([...manyLumpy(6), ...manyLumpy(8)])} with six or eight types, around the real ${Math.round(realLumpy)}` },
		{
			label: ZONES[2],
			open: true,
			note: direct
				? `On four scales, surveys from a blurred copy of the real children's lopsided spread match them in ${blurredReach} of ${direct.smooth.length}`
				: 'Not simulated'
		},
		{ label: ZONES[3], open: false, note: `Clumping ${range(bellLumpy)}; ${bellReach === 0 ? 'none' : bellReach} of ${bellLumpy.length} reach ${Math.round(realLumpy)}` }
	]);
	const zonesFit: Zone[] = $derived([
		{ label: ZONES[0], open: false, note: `Too clumped, and groups fit worse than scales by ${fitGap}` },
		{ label: ZONES[1], open: true, note: `Groups fit worse than scales, but many groups can imitate scales` },
		{ label: ZONES[2], open: true, note: 'Scales fit best; one group on top improves the fit score by 7' },
		{ label: ZONES[3], open: false, note: 'Fits better than groups, but too smooth' }
	]);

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
		<h1>Our four autism groups replicated. So did {noTypesPass} of {sets} simulated surveys with no groups in them.</h1>
		<p class="standfirst">
			Studies that report subtypes of autism check them by building the groups twice, from different children, and seeing whether
			they come back. We sorted {n} autistic children into four groups by their other diagnoses, and ours came back. So did most
			surveys made by computer in which children have no subtypes at all, so that check cannot tell whether subtypes are real. Two
			other checks can. They show these children are not four types like ours: they differ by degree, more unevenly than a smooth
			bell curve, in a way that many overlapping types would also produce.
		</p>
		<p class="byline">
			By Chris Reger and Haley Berger, graduate students at Northern Arizona University, for a course on finding groups in data. A
			class project, not peer reviewed. <a href={resolve('evidence/')}>Evidence</a>, <a href="{REPO}/tree/main/paper">paper</a>,
			<a href={REPO}>code</a>.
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
			We sorted all {n} children into four groups, the way a study looking for subtypes would. A sorting always produces
			<strong>groups</strong>, whether or not children come in types; we named ours after the diagnoses common in each:
			{names[0]} ({share('weighted_share_fewer')} of autistic children in the US), {names[1]} ({share('weighted_share_developmental')}),
			{names[2]} ({share('weighted_share_mental_health')}) and {names[3]} ({share('weighted_share_both')}).<Note
				label="About the shares"
				>The models are fit without the survey's weights and describe the surveyed children. The shares use the weights, so they
				estimate all US autistic children aged 6 to 17 whose parent reports a current diagnosis. They round to 101%.</Note
			>
		</p>
		<p class="prose">
			Then we checked how much the result depends on which families happened to answer. We made {followed.resamples} stand-in
			versions of the survey by drawing families at random from the real ones, so that some appear twice and some not at all,
			and sorted each version again. These answers were put in the {names[sides[0].group]} group {sides[0].count} times and in the
			{names[sides[1].group]} group {sides[1].count} times.
		</p>
		<FlipReplay sequence={followed.sequence} {names} />
		<p class="prose">
			The answers never changed. The label changed because these answers sit on a border between two groups: the main sorting
			itself gave them {percent(first.p)} {first.name} and {percent(second.p)} {second.name}, and each re-run moves the border a little.
			This is common. For {unsure} of all the children, the sorting is less than 80% sure of the group it gives them.
		</p>
		<p class="prose">
			Subtypes are meant to be used: to decide which children are studied together, and in time what support a child is offered. A
			label that changes when nothing about the child has changed is a poor basis for either. Borders like this exist in any
			sorting, even of children who do come in types{#if copy}<Note label="Borders in a world with types"
					>We ran the same re-runs on a set made by computer from four true types: the same answers kept their usual group
					{copy.labels.four_types.row_stays} times in {copy.labels.four_types.resamples}.</Note
				>{/if}, so the flip shows what a label is worth near a border. Whether the types are real is a separate question, and
			studies answer it with tests.
		</p>
	</section>

	<section class="wide step" id="looking" aria-labelledby="looking-h">
		<p class="role">2 of {TOTAL}</p>
		<h2 id="looking-h">Pictures cannot settle it</h2>
		<p class="prose">
			Below are three sets of {n} children: the real children, a set made by computer with no types, and a set made with four
			types. Each is drawn on two scales: across, how many developmental and language diagnoses a child has; up, how many
			mental-health and behavioral ones. Sort each set into four groups and see whether you can tell which one has types.
		</p>
		<SortedPanels sets={extras.sorted} />
		<p class="prose after-figure">
			They look alike, and our way of drawing is part of the reason. Eighteen yes-or-no answers place a child only roughly, so
			each dot is one random draw of where a child's answers could put them, under a model that assumes a smooth bell curve.
			That pulls every set toward one round cloud, types or not. That is why studies rely on tests.
		</p>
		{#if failure}
			<p role="alert">The map could not load. {failure} Reloading the page usually fixes this.</p>
		{:else if !map}
			<p class="loading">Loading the {n} children.</p>
		{:else}
			<ChildMap
				children={map.children}
				profiles={map.profiles}
				model={data.model}
				colorBy="group"
				label="Map of {n} autistic children, colored by group"
				highlight={exampleRow < 0 ? undefined : exampleRow}
			/>
			<p class="caption">
				Every real child, colored by group. Ringed: the {example.count} children with ADHD and anxiety only. Identical answers
				scatter because each dot is a separate random draw. Their average position sits on the border between purple and gray,
				as the bar below shows.
			</p>
			<div class="bar">
				<ProbabilityBar probabilities={example.class_probabilities} groups={data.model.classes} />
			</div>
		{/if}
	</section>

	<section class="wide step" id="tests" aria-labelledby="tests-h">
		<p class="role">3 of {TOTAL}</p>
		<h2 id="tests-h">The usual test passes without types</h2>
		<p class="prose">
			The test subtype studies rely on most is replication: build the groups twice, from different children, and score how often
			both versions put a child in the same group, from 0 (no better than chance) to 1 (identical). Before fitting anything we set
			the pass mark at {MARK}.<Note label="About the score and the pass mark"
				>The score is the adjusted Rand index. 0.65 is the lower bound of "moderate" agreement in a widely cited guide (<a
					href={STEINLEY}>Steinley 2004</a
				>), written for agreement with a known true grouping; we use it for agreement between two fitted ones.</Note
			>
			We ran it four ways: groups built on 2016 to 2021 against groups built on 2022 to 2024; groups built on 2016 to 2024 against
			the 2025 survey, which we kept aside until the end; and the children aged 6 to 11, then 12 to 17, sorted on their own. Our
			groups passed all four, scoring {list(rows.map((r) => r.real.toFixed(2)))}.
		</p>
		<p class="prose">
			Then we made surveys by computer, {sets} for each of three kinds of children. Each survey is the size of the real one and
			matches it in how common each diagnosis is, which diagnoses go together, and how both change with age and survey year. The
			only thing that differs is how the children are built:
		</p>
		<ul class="prose defs">
			<li>
				<strong>Four types like ours</strong>: our four groups treated as true. Each child belongs to one, and children of a
				group share its rates of each diagnosis.
			</li>
			<li>
				<strong>Many overlapping types</strong>: eight groups fitted the same way, eight being the number of groups that fits
				best. Their borders overlap, so many children sit between groups.
			</li>
			<li>
				<strong>Scales</strong>: no groups at all. Every child has more or less of a few things, the way people vary in height
				without coming in "tall" and "short" kinds. These surveys use four scales, the best-fitting number, and spread the children
				along them in a smooth bell curve.
			</li>
		</ul>
		<p class="look">
			What to look for: the black bars are the real children; open circles are surveys with scales; squares are surveys with four
			types. Slide the pass mark and watch the counts.
		</p>
		<ChecksChart {rows} {lowest} fixed={MARK} />
		<p class="prose">How many surveys passed all four versions of the test:</p>
		<ul class="prose tally">
			{#each worlds as w}
				<li><strong>{w.pass} of {w.sets}</strong> {w.label.toLowerCase()}</li>
			{/each}
		</ul>
		<p class="prose">
			Put the other way: if autistic children had no types at all, a study running these four tests would see a pass about
			{percent(noTypesPass / sets)} of the time, nearly as often as with four types. So passing tells you very little.
			{#if ladder}The closer we made the scales surveys to the real one, the more often they passed: {ladder.two} of {sets} with two
				scales, {ladder.four} with four, and {noTypesPass} with four scales that change with age and survey year.{/if} A stricter mark
			does not help. Raise it just past the real children's lowest score, {realLowest.toFixed(3)}, and our groups fail, while
			{list(worlds.map((w) => `${stillPassKind(w.key)} ${w.short}`))} still pass.<Note label="Each test, and where the real children rank"
				>Scales surveys passing each test: {list(rows.map((r) => `${r.noGroups.filter((v) => v >= MARK).length} (${r.label.toLowerCase()})`))}.
				The 2025 test is the hardest to pass. On every test the real children's score falls inside the range of every kind of
				survey, mostly in the lower half; the full ranks are on <a href={evidence('replication')}>Evidence</a>.</Note
			>
		</p>
		<VerdictRuler title="After replication" zones={zonesReplication} />
	</section>

	<section class="wide step" id="apart" aria-labelledby="apart-h">
		<p class="role">4 of {TOTAL}</p>
		<h2 id="apart-h">What does tell them apart</h2>
		<h3 class="check">Clumping</h3>
		<p class="prose">
			If children came in four types like ours, most would pile up at four spots, with few in between. We gave every survey a
			<strong>clumping score</strong>: how much better its answers fit when the children's spread along the two scales may have
			lumps than when it must be one smooth bell.<Note label="How the clumping score is computed"
				>The spread is estimated with no assumed shape (a nonparametric maximum likelihood estimate on a grid), and the score is
				its gain in log-likelihood over a bell curve. Yes-or-no answers make the estimate somewhat lumpy even for smooth data,
				which is why even the scales surveys score above 0; the score means something only beside the same score for
				surveys made by computer.</Note
			>
			Higher means more clumped. The real children score {Math.round(realLumpy)}.
		</p>
		<KindStrip
			rows={kinds}
			real={realLumpy}
			max={220}
			ticks={[0, 50, 100, 150, 200]}
			realLabel="Real children:"
			axis="Clumping score (higher: more clumped)"
		/>
		<p class="prose after-figure">
			Surveys with four types like ours pile up far more than the real children ({range(typesLumpy)}). Surveys with scales and a
			smooth bell pile up less ({range(bellLumpy)}): {bellReach === 0 ? 'none' : bellReach} of the {bellLumpy.length} reaches
			{Math.round(realLumpy)}. Surveys with six or eight overlapping types land around the real children. So these children are not
			four types like ours, and their spread is not a smooth bell either.<Note label="How much this depends on how the surveys are made"
				>The scales surveys' range moves with how they are built: {range(shape('continuum'))} with two scales, {range(noTypesLumpy)}
				with four, and {range(bellLumpy)} with four scales that change with age and survey year, the version shown. The real children
				are above all three.{#if direct}&nbsp;Measured on four scales directly, no bell-shaped survey reaches the real children, but
					surveys drawn from a blurred copy of their own lopsided spread do in {direct.smooth.filter((x) => x >= direct.real).length} of
					{direct.smooth.length}.{/if} Clumping surveys take longer to score, so there are 50 of each kind here and 100 for
				replication.</Note
			>
		</p>
		<VerdictRuler title="After clumping" zones={zonesClumping} />
		<h3 class="check">Fit</h3>
		<p class="prose">
			Last, we asked which model describes the 18 answers most simply, with a <strong>fit score</strong> that rewards fit and charges
			for every number a model must estimate (the Bayesian information criterion). Four scales beat every number of groups we tried,
			from 1 to 12. The best number of groups, {bestGroups.size}, falls short by {fitGap}; a difference of 10 is usually read as very
			strong.<Note label="About the fit score"
				>Lower is better: four scales {Math.round(scalesBic).toLocaleString('en-US')}, {bestGroups.size} groups
				{Math.round(bestGroups.bic).toLocaleString('en-US')}. Nine to twelve groups score worse than eight. The threshold of 10 is
				from Kass and Raftery (1995).</Note
			>
			Many groups can imitate scales, so fit cannot rule out many overlapping types. And the scales model it favors assumes a
			smooth bell, which clumping has just ruled out. The two checks fit together: these children differ by degree, but unevenly.
			Adding one group on top of the scales, the simplest way to make their spread uneven, improves the fit score by 7, and
			more groups do not help.
		</p>
		<VerdictRuler title="After fit" zones={zonesFit} verdict="Where these children are" />
		<p class="prose">
			Whatever unevenness there is could also come from how diagnoses are given: who is evaluated, by whom, and how many
			diagnoses one visit produces depend on access and money as well as on the child. One survey of yes-or-no diagnoses cannot
			separate these.
		</p>
	</section>

	<section class="wide step" id="meaning" aria-labelledby="meaning-h">
		<p class="role">5 of {TOTAL}</p>
		<h2 id="meaning-h">What it means</h2>
		<p class="prose conclusion">
			These children are not four types like ours. They differ by degree, but unevenly, with more children bunched together than a
			bell curve predicts. Many overlapping types would look much the same, and these data cannot tell the two apart. That does not
			mean autism has no subtypes: yes-or-no diagnoses reported by parents may be unable to show subtypes even where they exist. A
			scale built from diagnoses only counts how many a child has been given. It says nothing of strengths, needs, or what a
			child's life is like.
		</p>
		<h3>What a label is worth</h3>
		<p class="prose">
			We predicted three answers no model saw, for the {data.numbers.children_2025.value.toLocaleString('en-US')} children in the 2025
			survey: whether the parent rates the child's autism as severe, whether the child went without health care they needed, and
			whether they went to an emergency room. Each prediction was scored against a model that knows only how many diagnoses a child
			has. Knowing a child's group did worse than that count on {word(groupWorse)} of the three, and better by {groupBest.toFixed(1)}%
			on the other. A child's place on the two scales beat the group label on {scalesBetter === 3 ? 'all three' : `${word(scalesBetter)} of the three`}.<Note
				label="How prediction was scored"
				>Models were fit on 2016 to 2024 and scored by log loss on the 2025 children, as a percent improvement over the count of
				diagnoses. None of the models predicts these answers well. Details are on <a href={evidence('outcomes')}>Evidence</a>.</Note
			>
		</p>
		<p class="prose">
			The differences between children are still real, and some matter now. In the group with both kinds of diagnoses,
			{percent(care[3].share)} of children went without health care they needed in the past year, against {percent(care[0].share)} in
			the group with the fewest.<Note label="About these rates"
				>Weighted to US autistic children, with 95% intervals of {percent(care[3].low)} to {percent(care[3].high)} and
				{percent(care[0].low)} to {percent(care[0].high)}. They are not adjusted for insurance or income.</Note
			>
			Along the scales the pattern is the same: the more mental-health and behavioral diagnoses, the more often care was missed.
			That is a reason for clinics and insurers to look at access to care for these children, and it needs no subtype.
		</p>
		<h3>The four subtypes in the news</h3>
		<p class="prose">
			In 2025 a <a href={LITMAN}>study in Nature Genetics</a> by Litman and colleagues reported four autism subtypes from far richer
			data: detailed questionnaires about each child, and genetic tests. Its four are described much like ours: one with social and
			behavioral challenges and few developmental delays, like our {names[2]} group; one with developmental delays, like our
			{names[1]} group; one with milder challenges throughout, like our group with {names[0]}; and one broadly affected, like our
			group with both. Our four sit at the four corners of the two scales, which is where a sorting of children on two scales
			would put four groups, so the resemblance cannot tell types from scales.
		</p>
		<p class="prose">
			Their subtypes were checked mainly by refitting on half the children and by replication in a second group of children, the
			kinds of test that pass here without types. They compared their results with shuffled data, which has neither types nor
			scales, but not with children on scales. Their genetic differences between subtypes are evidence of a kind we have nothing
			like, and we did not reanalyze their data. So their subtypes are neither disproved nor settled.
		</p>
		<h3>What to do with this</h3>
		<p class="prose">
			For autistic readers and families: this study is about what parents told a survey, and no autistic person helped shape it. A
			group on this page summarizes a list of diagnoses; it is not a kind of person. Research that sorts autistic people into types
			should show that its types would not appear just as neatly among people who vary by degree, and it should ask autistic people
			what the sorting is for.
		</p>
		<p class="prose">
			For researchers: before reading a passed test as support for subtypes, run the same test on surveys made with no subtypes,
			matched to the real data, and report both. <a href={evidence('recipe')}>The recipe</a> and every number are on the Evidence page.
		</p>
		<p class="prose ending">
			And for the parent of a child with ADHD and anxiety: nothing here can tell you which group your child is in, because for
			children like yours the answer depends on which other families answered the survey. What does not change are your child's
			diagnoses and needs, and the support that fits them. If someone offers your child a subtype, it is fair to ask what it changes
			about that support.
		</p>
		<p class="prose handoff">
			<a href={resolve('evidence/')}>See the evidence</a> for every test, the literature behind it and what it cannot show, or
			<a href={resolve('explore/')}>explore the children</a> yourself.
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
	.bar {
		max-width: 30rem;
		margin-bottom: 1.5rem;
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
	.defs li + li,
	.tally li + li {
		margin-top: 0.4rem;
	}
	.tally {
		list-style: none;
		padding-left: 0;
		font-variant-numeric: tabular-nums;
	}
	.check {
		margin-top: 2rem;
	}
	.after-figure {
		margin-top: 1.5rem;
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
