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
	import { loadData, type Children, type Profiles } from '#lib/data.ts';
	import { improvementOverCount, lowestBySet, position, realBeats, simulationRows } from '#lib/evidence.ts';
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
		{ id: 'looking', label: 'You cannot tell by looking' },
		{ id: 'tests', label: 'The tests pass both' },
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
	const stillPass = $derived(passAll(lowest.none, realLowest + 0.0005));
	// Below every set built from four types fitted to everyone, which do not change with age or era.
	const belowEveryone = $derived(sim.checks.filter((c) => position(sim.real[c], sim.kinds.four_types.scores[c]) === 'below').length);
	const WORDS = ['no', 'one', 'two', 'three', 'four'];
	const word = (k: number) => WORDS[k] ?? String(k);
	const list = (xs: (string | number)[]) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`);

	// Where the real children rank in each world: no types, four types, and eight overlapping types when that run is in.
	const eight = $derived(Boolean(sim.kinds.eight_types_age_year));
	const worlds = $derived(
		[
			{ key: sim.main, label: 'No types', short: 'with no types' },
			{ key: sim.types_main, label: 'Four types', short: 'with four types' },
			{ key: 'eight_types_age_year', label: 'Eight overlapping types', short: 'with eight' }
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
	const kinds = $derived(
		[
			{ label: 'No types: two scales', values: shape('continuum'), color: WORLD.scales },
			{ label: 'No types: four scales', values: noTypesLumpy, color: WORLD.scales },
			{ label: 'Eight overlapping types', values: manyLumpy(8), color: WORLD.types, square: true },
			{ label: 'Six overlapping types', values: manyLumpy(6), color: WORLD.types, square: true },
			{ label: 'Four types like ours', values: typesLumpy, color: WORLD.types, square: true }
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
		<h1>Our autism subtypes replicated. So did {noTypesPass} of {sets} simulated surveys with no subtypes in them.</h1>
		<p class="standfirst">
			We sorted {n} autistic children into four groups by their other diagnoses. Built again from other years and ages, the groups
			came back, which subtype studies report as support. Most surveys made by computer with no groups in them passed the same
			tests. The checks that could tell the two apart ruled out four clean types like ours, and left open smooth scales or many
			overlapping types.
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
			We sorted all {n} children into four groups, the way a study looking for subtypes would. Then we checked how much the result
			depends on which families happened to answer: we made {followed.resamples} stand-in versions of the survey by drawing families
			at random from the real ones, so that some appear twice and some not at all, and sorted each version again.<Note
				label="How the re-runs were made"
				>A bootstrap: {followed.resamples} resamples of the same size, drawn with replacement, each refit with the same four-group
				model. Groups were matched across re-runs by their diagnosis profiles.</Note
			>
			These answers were put in the {names[sides[0].group]} group {sides[0].count} times and in the {names[sides[1].group]} group
			{sides[1].count} times.
		</p>
		<FlipReplay sequence={followed.sequence} {names} />
		<p class="prose">
			The answers never changed. The label changed because these answers sit on a border between two groups. In the main sorting the
			model itself was barely sure: {percent(first.p)} {first.name}, {percent(second.p)} {second.name}. A slightly different mix of
			families moves the border a little, and every child with these answers changes label at once. This is not a rare corner: for
			{unsure} of all the children, the sorting is less than 80% sure of the group it gives them.{#if copy}<Note
					label="Do flips mean there are no types?"
					>No. Borders move in any sorting. We ran the same re-runs on one set we built from four true types: the same answers kept
					their usual group {copy.labels.four_types.row_stays} times in {copy.labels.four_types.resamples}. In one set with no types
					they kept it {copy.labels.no_types.row_stays} times, and in a second run on the real children {copy.labels.real.row_stays}.
					The share the sorting is less than 80% sure about is similar too: {percent(copy.labels.real.unsure_share)} of the real
					children, {percent(copy.labels.four_types.unsure_share)} with four true types, {percent(copy.labels.no_types.unsure_share)}
					with none. The flip shows what a label is worth near a border; whether there are types is the question for the tests
					below.</Note
				>{/if}
		</p>
		<p class="prose">
			Subtypes are meant to be used: to decide which children are studied together, and in time what support a child is offered. A
			label that changes when nothing about the child has changed is a poor basis for either. Studies that propose subtypes run
			tests to show their groups are more than an accident of one sample. We asked whether passing those tests shows that children
			come in types at all.
		</p>
		<p class="prose">
			Two words carry the rest of this page. If children come in <strong>types</strong>, there are a few kinds of child and each
			child belongs to one. If they vary along <strong>scales</strong>, every child has more or less of something and there are no
			natural dividing lines, the way people vary in height without coming in "tall" and "short" kinds.
		</p>
	</section>

	<section class="wide step" id="looking" aria-labelledby="looking-h">
		<p class="role">2 of {TOTAL}</p>
		<h2 id="looking-h">You cannot tell by looking</h2>
		<p class="prose">
			Below are three sets of {n} children. One is the real children. The other two were made by a computer from models fitted to
			the real answers: in one, children vary along scales and there are no types; in the other, children come in four true
			types. Each set is drawn the usual way, on two scales: how many developmental and language diagnoses a child has, and how
			many mental-health and behavioral ones. That way of drawing smooths every set into one round cloud, types or not, so a
			picture like this cannot show types even where they exist.<Note label="Why the picture smooths"
				>Each child is placed at the position the two-scale model expects for their answers. That model assumes children spread
				in a bell curve, so every set is pulled toward one cloud.</Note
			>
			Sort each set into four groups and see whether you can still tell which one has the types.
		</p>
		<SortedPanels sets={extras.sorted} />
		<p class="prose after-figure">
			In the real children the four groups are: {names[0]} ({share('weighted_share_fewer')} of autistic children in the US),
			{names[1]} ({share('weighted_share_developmental')}), {names[2]} ({share('weighted_share_mental_health')}) and {names[3]}
			({share('weighted_share_both')}). We named each group after the diagnoses common in it.<Note label="About the shares"
				>Shares use the survey's weights, so they estimate all US autistic children aged 6 to 17 whose parent reports a current
				diagnosis, not only those surveyed.</Note
			>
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
				Every real child, colored by group. Across: more developmental and language diagnoses. Up: more mental-health and
				behavioral diagnoses. Ringed: the {example.count} children with ADHD and anxiety only. Each dot is one random draw of
				where a child's answers could place them, because 18 yes-or-no answers place a child only roughly; that is why identical
				answers scatter. Their average position sits on the border between purple and gray, as the bar below shows.
			</p>
			<div class="bar">
				<ProbabilityBar probabilities={example.class_probabilities} groups={data.model.classes} />
			</div>
		{/if}
	</section>

	<section class="wide step" id="tests" aria-labelledby="tests-h">
		<p class="role">3 of {TOTAL}</p>
		<h2 id="tests-h">The tests pass our groups, and children with no types</h2>
		<p class="prose">
			The strongest test a subtype study can run is replication: build the groups twice, from different children, and see whether
			both versions sort a child the same way. Few studies run it; when they do, a pass is read as support. The score runs from 0, no better than chance, to 1, identical. Before fitting anything we
			set the pass mark at {MARK}.<Note label="About the score and the pass mark"
				>The score is the adjusted Rand index. 0.65 is the lower bound of "moderate" agreement in a widely cited guide (<a
					href={STEINLEY}>Steinley 2004</a
				>), which was written for agreement with a known true grouping; we use it for agreement between two fitted ones.</Note
			>
			We ran the test four ways, including on the 2025 survey, which we kept aside until the end.<Note label="The four tests"
				>Groups built on 2016 to 2021 against groups built on 2022 to 2024; the 2016 to 2024 groups against groups built on 2025
				alone; and the children aged 6 to 11, then 12 to 17, sorted on their own and compared with the groups built on everyone. The first two
				are replication in the strict sense; the age tests are consistency checks, because the groups built on everyone include the
				children being tested.</Note
			>
		</p>
		<p class="prose">
			Then we ran the same four tests on {sets} sets of computer-made children with no types in them. Each set is the size of the
			real survey and comes from a model fitted to the real answers, so it has the same rates of each diagnosis{#if sim.main === 'no_types_age_year'}, the same links
			between them, and the same changes with age and survey year{:else}&nbsp;and the same links between them{/if}. The only
			thing it lacks is types.<Note
				label="The model behind the simulated children"
				>Four continuous scales and no groups, the best-fitting model of that kind, fitted separately for each age band (6 to 11,
				12 to 17) and survey era (2016 to 2021, 2022 onward). How well these sets copy the real answers is on <a
					href={evidence('simulations')}>Evidence</a>.</Note
			>
			We also made {typeSets} sets from our four groups, treated as four true types{#if sim.types_main === 'four_types_age_year'},
				again changing with age and survey era{/if}.
		</p>
		<p class="look">
			What to look for: the black bars are the real children; each open circle is one set with no types. Then slide the pass mark
			and watch the three counts.
		</p>
		<ChecksChart {rows} {lowest} fixed={MARK} />
		<p class="prose">
			At our mark the real children pass all four tests, and so do {noTypesPass} of the {sets} sets with no types. Put the other way:
			if autistic children did not come in types at all, a study running these four tests would see a pass about
			{percent(noTypesPass / sets)} of the time. {#if ladder}The more the sets with no types were made like the real survey, the more
				often they passed: {ladder.two} of {sets} with two scales, {ladder.four} with four, and {noTypesPass} when answers also change
				with age and survey era.{/if} A stricter mark does not help: raise it just past the real children's lowest score,
			{realLowest.toFixed(3)}, and they fail, while {stillPass} of the {sets} sets with no types still pass.
		</p>
		<p class="prose">
			Do the scores tell the worlds apart where the pass does not?{#if eight}&nbsp;We also built
				{sim.kinds.eight_types_age_year.sets} sets from eight types with blurrier borders, the best-fitting number among models with
				groups, again changing with age and survey era.{/if} The table shows how many sets of each kind the real children's score beats on each test, and how many sets pass
			all four.
		</p>
		<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
		<div class="table-wrap" role="region" aria-label="Where the real children rank among each kind of simulated set; scrolls sideways on small screens" tabindex="0">
			<table class="ranks">
				<caption>Sets of 100 that the real children's score beats, test by test</caption>
				<thead>
					<tr>
						<th scope="col">Simulated sets</th>
						{#each rows as row}<th scope="col">{row.label}</th>{/each}
						<th scope="col">Pass all four</th>
					</tr>
				</thead>
				<tbody>
					{#each worlds as w}
						<tr>
							<th scope="row">{w.label}</th>
							{#each rows as row}<td class="num">{w.beats[row.key]}</td>{/each}
							<td class="num">{w.pass}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<p class="prose">
			The real children land inside the range of every kind on every test, mostly in the lower half. Passing is common in every world:
			{list(worlds.map((w) => `${w.pass} of ${w.sets} sets ${w.short}`))} pass all four tests. So replication cannot say which of these
			worlds the real children come from.{#if sim.types_main === 'four_types_age_year'}<Note label="Why the types change with age and era"
					>An earlier comparison used four types fitted to all the children at once, which do not change with age or survey era. Against
					those, the real children scored below every set on {word(belowEveryone)} of the {word(rows.length)} tests. That comparison
					was unfair to types: the sets with no types changed with age and era, and the sets with types did not.</Note
				>{/if}<Note label="The rest of the checklist"
				>Subtype studies use other checks too, such as a second clustering method and resampling stability. Ours on each are on <a
					href={evidence('checklist')}>Evidence</a
				>.</Note
			>
		</p>
	</section>

	<section class="wide step" id="apart" aria-labelledby="apart-h">
		<p class="role">4 of {TOTAL}</p>
		<h2 id="apart-h">What does tell types from scales</h2>
		<p class="prose">
			If children come in types, they pile up: many children with nearly the same mix of diagnoses, and few in between. For each
			set we measured how much better its answers fit when the spread of children along the two scales may
			take any shape, lumps and all, than when it must be one smooth bell.<Note label="How lumpiness is measured"
				>The spread is estimated with no assumed shape (a nonparametric maximum likelihood estimate on a grid), with the scales held
				as fitted, and lumpiness is its gain in log-likelihood over a standard normal spread. The estimate is lumpy even for smooth
				data, so the number means something only beside the same number for simulated sets. Pictures of the spreads are on <a
					href={evidence('clumping')}>Evidence</a>.</Note
			>
			Higher means more clumped.
		</p>
		<KindStrip
			rows={kinds}
			real={realLumpy}
			max={260}
			ticks={[0, 50, 100, 150, 200, 250]}
			realLabel="Real children:"
			axis="How much the children pile up (higher: more clumped)"
		/>
		<p class="prose after-figure">
			Sets built from four types like ours pile up far more than the real children ({range(typesLumpy)}, against
			{Math.round(realLumpy)}){#if sim.lumpy_matched}, even with the types changing by age and survey era as the no-type sets do{/if}. Sets with no types pile up less ({range(noTypesLumpy)} with four scales){#if manyLumpy(6).length && manyLumpy(8).length},
				and sets built from six or eight overlapping types land around the real children ({range(manyLumpy(6))} and
				{range(manyLumpy(8))}){/if}. So clumping rules out four clean types like ours, which replication could not. It leaves two descriptions standing:
			smooth scales with a little grouping on top, or many types that overlap.{#if direct}<Note label="Measured on four scales"
					>On the four best-fitting scales directly: real children {Math.round(direct.real)}; sets from smooth bell-shaped scales
					{range(direct.bell)}, none reaching it; sets drawn from a blurred copy of the real children's own spread
					{range(direct.smooth)}, of which {direct.smooth.filter((x) => x >= direct.real).length} of {direct.smooth.length} reach it. So
					the grouping on top of the scales is small and not certain. A model with scales and groups together is on <a
						href={evidence('mixture')}>Evidence</a>.</Note
				>{/if}
		</p>
		<p class="prose">
			One test does favor scales. We scored each model on how well it accounts for the 18 answers, with a penalty for every number
			it has to estimate (the Bayesian information criterion). Four scales beat every number of groups we tried, from 1 to 12; the
			best, {bestGroups.size} groups, falls short by {fitGap} points, where a gap of 10 already counts as very strong.<Note
				label="About the fit"
				>Lower is better: four scales {Math.round(scalesBic).toLocaleString('en-US')}, {bestGroups.size} groups
				{Math.round(bestGroups.bic).toLocaleString('en-US')}. Nine to twelve groups score worse than eight. The threshold of 10 is
				from Kass and Raftery (1995). All fits are on <a href={evidence('fit')}>Evidence</a>.</Note
			>
			A model with enough groups can imitate scales, so this does not rule groups out. It says scales describe these answers more
			simply.
		</p>
		<p class="prose">
			Whatever grouping there is could also come from how diagnoses are given: who is evaluated, by whom, and how many diagnoses
			one visit produces depend on access and money as well as on the child. Yes-or-no diagnoses from one survey cannot separate
			these.
		</p>
	</section>

	<section class="wide step" id="meaning" aria-labelledby="meaning-h">
		<p class="role">5 of {TOTAL}</p>
		<h2 id="meaning-h">What it means</h2>
		<p class="prose conclusion">
			On these data, passing the usual tests did not show that autistic children come in types. The checks that could tell the
			difference ruled out four clean types like ours, and fit favored scales. That does not show there are no subtypes:
			yes-or-no diagnoses reported by parents may be unable to show subtypes even if they exist, and many types with blurry borders
			would look much the same. A scale built from diagnoses is also a kind of sorting, and it only counts how many diagnoses a
			child has been given. It says nothing of strengths, needs, or what a child's life is like.
		</p>
		<h3>What the groups predict</h3>
		<p class="prose">
			Groups are often defended by what they predict. We predicted three answers no model saw, for the children in the 2025 survey:
			whether the parent calls the child's autism severe, whether the child went without health care they needed, and whether they
			went to an emergency room. Knowing a child's group predicted these worse than counting the child's diagnoses on
			{word(groupWorse)} of the three{#if groupWorse === 2}, and better by {groupBest.toFixed(1)}% on the other{/if}. The child's place on the
			two scales beat the group label on {scalesBetter === 3 ? 'all three' : `${word(scalesBetter)} of the three`}.<Note label="How prediction was scored"
				>Models were fit on 2016 to 2024 and scored by log loss on the 2025 children, as a percent improvement over a model that knows
				only the number of diagnoses. None of the models predicts these answers well. Details are on <a href={evidence('outcomes')}
					>Evidence</a
				>.</Note
			>
		</p>
		<p class="prose">
			The differences between groups are still differences between real children, and some matter now. In the group with both kinds
			of diagnoses, {percent(care[3].share)} of children went without health care they needed in the past year, against
			{percent(care[0].share)} in the group with the fewest. The same gap appears along the scales: the more mental-health and
			behavioral diagnoses, the more often care was missed. That is a reason for clinics and insurers to look at access for these
			children, and it needs no subtype.
		</p>
		<h3>The four subtypes in the news</h3>
		<p class="prose">
			In 2025 a <a href={LITMAN}>study in Nature Genetics</a> (Litman and colleagues) reported four autism subtypes from far richer
			data: detailed questionnaires about each child and genetic tests. Its four are described much like ours: one with social and
			behavioral challenges and few developmental delays, like our {names[2]} group; one with developmental delays, like our
			{names[1]} group; one with milder challenges throughout, like our group with {names[0]}; and one broadly affected, like our
			group with both. In our data those four sit at the four corners of two scales, which is where a sorting of children who vary
			along two scales would put them. The resemblance cannot say which is the case for their children.
		</p>
		<p class="prose">
			Its subtypes were checked mainly by refitting on half the children and by replication in a second group of children, the
			kinds of test that pass here when there are no types. It compared its results with shuffled data, which has neither types nor
			scales, but not with children who vary along scales. So its subtypes are not disproved, and not settled on this point. Its
			genetic differences between subtypes are evidence of a kind ours has nothing like, and we did not reanalyze its data.
		</p>
		<h3>What to do with this</h3>
		<p class="prose">
			For autistic readers and families: this study is about what parents told a survey, and no autistic person helped shape it. A
			group on this page summarizes a list of diagnoses; it is not a kind of person. Research that sorts autistic people into types
			should have to show that its types would not appear just as neatly among people who vary smoothly, and it should ask autistic
			people what the sorting is for.
		</p>
		<p class="prose">
			For researchers: before reading a passed test as support for subtypes, run the same test on data made with no subtypes, and
			report both. <a href={evidence('recipe')}>The recipe</a> and every number are on the Evidence page.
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
	.table-wrap {
		overflow-x: auto;
		margin-block: 1rem 1.5rem;
		max-width: 60rem;
	}
	.ranks {
		border-collapse: collapse;
		font-size: var(--step--1);
		min-width: 40rem;
	}
	.ranks caption {
		text-align: left;
		color: var(--ink-2);
		padding-bottom: 0.4rem;
	}
	.ranks th,
	.ranks td {
		text-align: left;
		padding: 0.35rem 0.75rem 0.35rem 0;
		border-bottom: 1px solid var(--rule);
		vertical-align: bottom;
		font-weight: 400;
	}
	.ranks thead th {
		font-weight: 600;
	}
	.num {
		font-variant-numeric: tabular-nums;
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
