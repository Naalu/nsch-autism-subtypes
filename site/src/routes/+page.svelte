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
	import TwoChecks, { type CheckKind } from '#lib/components/TwoChecks.svelte';
	import { loadData, type Children, type Profiles } from '#lib/data.ts';
	import { improvementOverCount, lowestBySet, realBeats, simulationRows } from '#lib/evidence.ts';
	import { resolve } from '$app/paths';
	import { percent, WORLD } from '#lib/groups.ts';

	let { data } = $props();

	const REPO = 'https://github.com/Naalu/nsch-autism-subtypes';
	const LITMAN = 'https://doi.org/10.1038/s41588-025-02224-z';
	const STEINLEY = 'https://doi.org/10.1037/1082-989X.9.3.386';
	const TOTAL = 4;
	const evidence = (anchor: string) => `${resolve('evidence/')}#${anchor}`;

	const steps = [
		{ id: 'child', label: 'One child, two labels' },
		{ id: 'tests', label: 'Replication passes without types' },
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

	// The replication checks against the story's main simulation with no types.
	const MARK = $derived(sim.pass_mark);
	const rows = $derived(simulationRows(sim));
	const lowest = $derived({ none: lowestBySet(sim, sim.main), types: lowestBySet(sim, sim.types_main), eight: sim.kinds.eight_types_age_year ? lowestBySet(sim, 'eight_types_age_year') : undefined });
	const sets = $derived(sim.kinds[sim.main].sets);
	const typeSets = $derived(sim.kinds[sim.types_main].sets);
	const passAll = (values: number[], mark: number) => values.filter((v) => v >= mark).length;
	const kindPass = (kind: string) => passAll(lowestBySet(sim, kind), MARK);
	const noTypesPass = $derived(passAll(lowest.none, MARK));
	// The headline quotes the best-fitting world with no types (four scales, two bells) when that run is in.
	const headlinePass = $derived(sim.kinds.two_bells ? kindPass('two_bells') : noTypesPass);
	const headlineSets = $derived(sim.kinds.two_bells ? sim.kinds.two_bells.sets : sets);
	// Where the real children rank: tests on which most no-type and four-type surveys replicate better.
	const beatsNone = $derived(realBeats(sim, sim.main));
	const beatsTypes = $derived(realBeats(sim, sim.types_main));
	const lowTests = $derived(sim.checks.filter((c) => beatsNone[c] < sets / 2 && beatsTypes[c] < typeSets / 2));
	const lowShare = $derived(100 - Math.max(...lowTests.map((c) => Math.max(beatsNone[c], beatsTypes[c]))));
	const fixedBelow = $derived(sim.kinds.four_types ? sim.checks.filter((c) => realBeats(sim, 'four_types')[c] === 0).length >= 3 : false);
	// The realism ladder: simpler simulations with no types first, the story's own last.
	const ladderLow = $derived(Math.min(noTypesPass, ...(sim.kinds.no_types_two_scales ? [kindPass('no_types_two_scales')] : []), ...(sim.kinds.no_types_four_scales ? [kindPass('no_types_four_scales')] : [])));
	const ladder = $derived(
		sim.main === 'no_types_age_year' && sim.kinds.no_types_two_scales && sim.kinds.no_types_four_scales
			? { two: kindPass('no_types_two_scales'), four: kindPass('no_types_four_scales') }
			: null
	);
	const realLowest = $derived(Math.min(...rows.map((r) => r.real)));
	const stillPassKind = (kind: string) => passAll(lowestBySet(sim, kind), realLowest + 0.0005);
	const WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
	const word = (k: number) => WORDS[k] ?? String(k);
	const list = (xs: (string | number)[]) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`);

	// Where the real children rank in each world: no types, four types, and eight overlapping types when that run is in.
	const eight = $derived(Boolean(sim.kinds.eight_types_age_year));
	const worlds = $derived(
		[
			{ key: sim.types_main, label: 'Four types like ours', short: 'with four types' },
			{ key: 'eight_types_age_year', label: 'Eight overlapping types', short: 'with eight types' },
			{ key: sim.main, label: 'No types', short: 'with no types' }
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
	const fourGroups = $derived(groupFits.find((m) => m.size === 4) ?? bestGroups);
	const gapFour = $derived(Math.round(fourGroups.bic - scalesBic).toLocaleString('en-US'));

	// Prediction on the 2025 children, against a count of diagnoses.
	const OUTCOMES = ['severity', 'forgone_care', 'er_visits'];
	const predicted = $derived(
		OUTCOMES.map((o) => {
			const found = improvementOverCount(data.outcomes.heldout_2025, o);
			const of = (m: string) => found.find((r) => r.model === m)!.percent;
			return { group: of('class'), scales: of('factor scores') };
		})
	);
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
	const groupWorse = $derived(predicted.filter((p) => p.group < 0).length);
	const groupBest = $derived(Math.max(...predicted.map((p) => p.group)));
	const scalesBetter = $derived(predicted.filter((p) => p.scales > p.group).length);

	// The summary figure: every kind of simulated survey on replication and clumping.
	const repOf = (kind: string) => (sim.kinds[kind] ? lowestBySet(sim, kind) : null);
	const twoBells = $derived(sim.lumpy_two_bells ?? null);
	const twoChecks: CheckKind[] = $derived([
		{
			label: 'Four types like ours',
			world: 'types',
			marker: 'square',
			replication: lowestBySet(sim, sim.types_main),
			clumping: typesLumpy,
			verdict: 'Too clumped',
			out: true
		},
		{
			label: 'Eight overlapping types',
			world: 'types',
			marker: 'triangle',
			replication: repOf('eight_types_age_year'),
			clumping: manyLumpy(8).length ? manyLumpy(8) : null,
			verdict: 'Around the real children on both checks',
			out: false
		},
		{
			label: 'Six overlapping types',
			world: 'types',
			marker: 'diamond',
			replication: repOf('six_types_age_year'),
			clumping: manyLumpy(6).length ? manyLumpy(6) : null,
			verdict: 'Mostly just below the real children',
			out: false
		},
		{
			label: 'Scales, blurred copy of the real spread',
			world: 'scales',
			marker: 'dot',
			replication: repOf('blurred_scales'),
			clumping: sim.lumpy_blurred,
			verdict: 'Too clumped as built',
			out: false
		},
		...(twoBells
			? [
					{
						label: 'Scales, spread of two bells',
						world: 'scales' as const,
						marker: 'plus' as const,
						replication: repOf('two_bells'),
						clumping: twoBells,
						verdict: 'Just below the real children',
						out: false
					}
				]
			: []),
		{ label: 'Scales, smooth bell', world: 'scales', marker: 'circle', replication: lowestBySet(sim, sim.main), clumping: bellLumpy, verdict: 'Too smooth', out: true }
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
		<h1>Our four autism groups replicated. So did {headlinePass} of {headlineSets} simulated surveys with no subtypes in them.</h1>
		<p class="standfirst">
			In 2025 a widely reported study in Nature Genetics announced four subtypes of autism. Subtypes could one day decide what help
			a child is offered, and studies like that one treat replication as their strongest evidence: build the groups again from other
			children and see whether they come back. We sorted {n} autistic children into four groups by their other diagnoses, and ours
			came back. So did most surveys we simulated in which children have no subtypes at all. A second check, of how tightly children
			bunch together, finds them less bunched than four distinct types would be and more bunched than a single bell curve allows. Many overlapping
			types fit that, and so might scales filled unevenly; this survey cannot tell those two apart.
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
			from here on. A sorting always produces <strong>groups</strong>; <strong>types</strong> are real divisions among children,
			which groups might or might not reflect. We named our groups after the diagnoses common in each: {names[0]}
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
				types ({percent(copy.labels.four_types.unsure_share)}) and one without ({percent(copy.labels.no_types.unsure_share)}){/if}.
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
					>In one simulated survey with four types like ours (step 2 explains these), the same answers kept their usual group in
					{copy.labels.four_types.row_stays} of {copy.labels.four_types.resamples} redraws; in one with no types, {copy.labels.no_types
						.row_stays} of {copy.labels.no_types.resamples}. The real children's label flips more than either.</Note
				>{/if} That takes tests, starting with the one subtype studies treat as their strongest.
		</p>
	</section>

	<section class="wide step" id="tests" aria-labelledby="tests-h">
		<p class="role">2 of {TOTAL}</p>
		<h2 id="tests-h">Replication passes without types</h2>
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
			everyone. Our groups passed all four, scoring {list(rows.map((r) => r.real.toFixed(2)))}.
		</p>
		<p class="prose">
			Then we simulated surveys, {sets} of each kind. Each is the size of the real survey and matches it in how common each
			diagnosis is, which diagnoses go together, and how both change with age and survey year. Only how the children are built
			differs:
		</p>
		<ul class="prose defs">
			<li>
				<strong>Four types like ours</strong>: each child belongs to one of our four groups, treated as real types.<Note label="How"
					>Our four-group model, fitted separately for each age band (6 to 11, 12 to 17) and survey era (2016 to 2021, 2022 on),
					then used to generate children. Children of a type share its rate of each diagnosis.</Note
				>
			</li>
			<li>
				<strong>Eight overlapping types</strong>: the same with eight groups, the number that fits best among models with groups.
				Their borders overlap, so many children sit between them.
			</li>
			<li>
				<strong>No types (scales)</strong>: every child has more or less of a few things, the way people vary in height without
				coming in "tall" and "short" kinds.<Note label="How"
					>Four scales, the best-fitting number, again fitted for each age band and era, with children spread along them in a
					smooth bell curve. Step 3 shows the real children are not spread in a smooth bell; we use it here because it is the
					standard model with no types. Step 3 also tests scales with a lopsided spread.</Note
				>
			</li>
		</ul>
		<p class="look">
			What to look for: the black bars are the real children; open circles are surveys with no types; squares are surveys with four
			types; triangles are surveys with eight. Slide the pass mark and watch the counts.
		</p>
		<ChecksChart {rows} {lowest} fixed={MARK} />
		<p class="prose">
			All four tests passed: {list(worlds.map((w) => `${w.pass} of ${w.sets} surveys ${w.short}`))}. With no types, between
			{ladderLow} and {noTypesPass} of {sets} passed, depending on how closely we matched them to the real survey{#if sim.kinds.blurred_scales && sim.kinds.two_bells}. Two lumpier versions passed too: {kindPass('two_bells')} with a spread of
				two bells, the best-fitting model we found, and {kindPass('blurred_scales')} with a blurred copy of the real children's own spread{/if}. Passing
			barely tells four types from none{#if eight}, and surveys with {sim.kinds.six_types_age_year ? `six or eight overlapping types pass less often (${kindPass('six_types_age_year')} and ${kindPass('eight_types_age_year')})` : 'eight overlapping types pass less often'} than surveys with none{/if}.
		</p>
		<p class="prose">
			Where the real children land says more. On {word(lowTests.length)} of the four tests, at least {lowShare} of every 100
			surveys with no types, and of every 100 with four types like ours, replicate better than the real children do{#if fixedBelow}, and
			the real children score below every survey built from our four groups exactly as fitted{/if}. A stricter mark does not rescue
			the test: just above our own groups' lowest score, where our groups fail two tests, {stillPassKind(sim.types_main)} four-type
			surveys and {stillPassKind(sim.main)} no-type surveys still pass{#if sim.kinds.blurred_scales && sim.kinds.two_bells}, as do {stillPassKind('two_bells')} with two bells and
				{stillPassKind('blurred_scales')} with the blurred copy{/if}.<Note label="More on the replication results"
				>{#if ladder}With two scales {ladder.two} of {sets} passed, with four {ladder.four}, and with four that change with age and era
					{noTypesPass}.&nbsp;{/if}{#if sim.kinds.two_bells}The two lumpier versions are fitted once to all the children, not separately by
					age band and era.&nbsp;{/if}{#if eight}At the stricter mark, {stillPassKind('eight_types_age_year')} eight-type surveys also pass.&nbsp;{/if}On
				the 2025 test the real children sit in the upper part of the no-type and eight-type ranges and near the middle of the four-type
				range. "Our four groups exactly as fitted" means one four-group model fitted to all the children, not changing with age and
				era; those surveys pass every time. Full ranks are on <a href={evidence('replication')}>Evidence</a>.</Note
			>
		</p>
	</section>

	<section class="wide step" id="apart" aria-labelledby="apart-h">
		<p class="role">3 of {TOTAL}</p>
		<h2 id="apart-h">A second check narrows it</h2>
		<p class="prose">
			If children came in a few distinct types, most would pile up at a few spots, with few in between. Our second check gives every
			survey a <strong>clumping score</strong>: how much better its answers fit when children may pile up anywhere than when they
			must spread in one smooth bell. Higher means more clumped; the real children score {Math.round(realLumpy)}. It is our own
			measure, judged only against simulated surveys.<Note label="How the clumping score is computed"
				>The spread is a nonparametric maximum likelihood estimate on a grid along the two scales, refit for every survey, and the
				score is its gain in log-likelihood over a bell curve. Yes-or-no answers make the estimate somewhat lumpy even for smooth
				data, which is why even smooth surveys score above 0. Clumping takes longer to score than replication, so there are 50
				surveys of each kind here.</Note
			>
			Spread maps of what the score measures are on <a href={evidence('clumping')}>Evidence</a>.
		</p>
		<p class="prose">
			Here is every kind of simulated survey on both checks. Some were run through only one check, because each takes hours.
		</p>
		<TwoChecks kinds={twoChecks} real={{ replication: realLowest, clumping: realLumpy }} passMark={MARK} />
		<p class="prose">
			On replication every kind overlaps the real children; clumping separates them. Four types like ours bunch far more than the
			real children, and scales with a smooth bell far less. Eight overlapping types land around the real children. Six overlapping
			types fall mostly just below them{#if twoBells}, and so do scales with a spread of two bells (at most {Math.round(
					Math.max(...twoBells)
				)}, against the real {Math.round(realLumpy)}){/if}. The blurred copy of the real spread bunches more. With 50 surveys of each
			kind, "around" and "just below" are close calls.<Note label="The clumping comparison, version by version"
				>The no-type surveys' range moves with how they are built: {range(shape('continuum'))} with two scales, {range(noTypesLumpy)}
				with four, {range(bellLumpy)} with four that change with age and era (shown above). Measured on four scales instead of two,
				the blurred copy mostly falls below the real children{#if direct}&nbsp;({direct.smooth.filter((x) => x >= direct.real)
						.length} of {direct.smooth.length} reach them){/if}, so where it lands depends on how clumping is measured.</Note
			><Note label="A third check: fit"
				>The fit score (the Bayesian information criterion; lower is better) prefers four scales to any number of groups from 1 to 12,
				and to our four groups by a wide margin.{#if sim.spread_fit?.['2'] && sim.bunch}&nbsp;Letting the spread on those scales be a
					mix of two bells fits better still. The smaller bell holds about one child in {word(Math.round(sim.bunch.n_children / sim.bunch.n_bunch))}:
					children reported with none of ADHD, developmental delay, learning disability, speech disorder or intellectual
					disability, close to half of them with anxiety. Four scales with two bells {Math.round(sim.spread_fit['2']).toLocaleString('en-US')},{/if}
				four scales {Math.round(scalesBic).toLocaleString('en-US')}, eight groups {Math.round(bestGroups.bic).toLocaleString('en-US')} (worse by
				{fitGap}), our four groups {Math.round(fourGroups.bic).toLocaleString('en-US')} (worse by {gapFour}). A difference of 10 is usually
				read as very strong (Kass and Raftery 1995). Fit only ranks the models it is given, and many groups can imitate scales, so it
				cannot settle what remains. Details on <a href={evidence('fit')}>Evidence</a>.</Note
			>
		</p>
	</section>

	<section class="wide step" id="meaning" aria-labelledby="meaning-h">
		<p class="role">4 of {TOTAL}</p>
		<h2 id="meaning-h">What it means</h2>
		<p class="prose conclusion">
			These children are less bunched than four distinct types would be and more bunched than a single bell curve allows. Many overlapping
			types fit that, and so might scales filled unevenly; this survey cannot tell those two apart.
		</p>
		<p class="prose">
			Of the surveys we simulated, those with eight overlapping types came closest: the real children sit inside their range on
			clumping{#if eight}&nbsp;and on every replication test{/if}. Six overlapping types and scales with two bells fell just short on
			clumping.{#if sim.bunch}&nbsp;The best-fitting model we found sits close to
				that middle: four scales, plus a pile of about one child in {word(Math.round(sim.bunch.n_children / sim.bunch.n_bunch))} with
				none of the developmental or attention diagnoses.{/if} None of this means autism has no subtypes; diagnoses reported by parents
			may be unable to show subtypes even where they exist.
		</p>
		<p class="prose">
			Whatever grouping there is could also come from how diagnoses are given: who is evaluated, by whom, and how many diagnoses one
			visit produces depend on access and money as well as on the child. One survey of yes-or-no diagnoses cannot separate these.
		</p>
		<h3>What a label is worth</h3>
		<p class="prose">
			A group label predicted less than counting a child's diagnoses. For the {data.numbers.children_2025.value.toLocaleString(
				'en-US'
			)} children in the 2025 survey, we predicted whether the parent rates the child's autism as severe, whether the child went
			without needed care, and whether they went to an emergency room. The label did worse than the count on {word(groupWorse)} of the
			three and better by {groupBest.toFixed(1)}%, about the same, on the other.<Note label="How prediction was scored"
				>Models were fit on 2016 to 2024 and scored by log loss on the 2025 children, as a percent improvement over a model that knows
				only the number of diagnoses. None predicts these answers well. A child's place on the two scales beat the group label on {scalesBetter ===
				3
					? 'all three'
					: `${word(scalesBetter)} of the three`}, though it too loses to the count on emergency visits. Details are on
				<a href={evidence('outcomes')}>Evidence</a>.</Note
			>
		</p>
		<div class="gains"><GainBars rows={gainRows} /></div>
		<p class="prose">
			The differences between children still matter, wherever the borders fall. One in four children in the group with both kinds
			of diagnoses went without health care they needed in the past year, against about one in fourteen in the group with the
			fewest. Counting diagnoses shows the same rise without any groups:
		</p>
		<CareDots byGroup={care} groupNames={names} byCount={extras.outcomes.forgone_care.by_count} />
		<p class="prose">
			These rates are not adjusted for insurance or income, and children with more diagnoses need more care, so they have more to
			miss. Still, it is a reason for clinics and insurers to look at access to care for these children, and it needs no subtype.
		</p>
		<h3>The four subtypes in the news</h3>
		<p class="prose">
			In 2025 a <a href={LITMAN}>study in Nature Genetics</a> by Litman and colleagues reported four autism subtypes from far richer
			data: detailed questionnaires about each child's traits and development, and genetic tests. Its four are described much like
			ours, from one with social and behavioral challenges to one broadly affected. Split children high and low on two scales and you
			get four corners like these, with or without types, so the resemblance proves nothing either way.
		</p>
		<p class="prose">
			Their subtypes were checked mainly by refitting on half the children and by replication in a second group of children, the
			kinds of test that pass here without types. They compared their results with shuffled data, which has neither types nor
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
			For researchers: before reading a passed test as support for subtypes, run the same test on surveys simulated with no
			subtypes, matched to the real data, and report both. <a href={evidence('recipe')}>The recipe</a> and every number are on the
			Evidence page.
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
