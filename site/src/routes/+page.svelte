<script lang="ts">
	import { onMount } from 'svelte';
	import ChecksChart from '#lib/components/ChecksChart.svelte';
	import ChildMap from '#lib/components/ChildMap.svelte';
	import FlipReplay from '#lib/components/FlipReplay.svelte';
	import Note from '#lib/components/Note.svelte';
	import ProfileRow from '#lib/components/ProfileRow.svelte';
	import SpreadPanels from '#lib/components/SpreadPanels.svelte';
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
	const lowest = $derived({ none: lowestBySet(sim, sim.main), types: lowestBySet(sim, sim.types_main), eight: sim.kinds.eight_types_age_year ? lowestBySet(sim, 'eight_types_age_year') : undefined });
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
			{ key: 'eight_types_age_year', label: 'Eight overlapping types', short: 'with eight types' },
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
	const groupWorse = $derived(predicted.filter((p) => p.group < 0).length);
	const groupBest = $derived(Math.max(...predicted.map((p) => p.group)));
	const scalesBetter = $derived(predicted.filter((p) => p.scales > p.group).length);

	// The summary figure: every kind of simulated survey on replication and clumping.
	const twoChecks: CheckKind[] = $derived([
		{ label: 'Four types like ours', world: 'types', replication: lowestBySet(sim, sim.types_main), clumping: typesLumpy, verdict: 'Too clumped', out: true },
		{
			label: 'Eight overlapping types',
			world: 'types',
			replication: eight ? lowestBySet(sim, 'eight_types_age_year') : null,
			clumping: manyLumpy(8).length ? manyLumpy(8) : null,
			verdict: 'Fits both',
			out: false
		},
		{ label: 'Six overlapping types', world: 'types', replication: null, clumping: manyLumpy(6).length ? manyLumpy(6) : null, verdict: 'Fits clumping', out: false },
		{
			label: 'Scales, uneven spread copied from the real children',
			world: 'scales',
			replication: null,
			clumping: sim.lumpy_blurred,
			verdict: 'Too clumped as built; a less uneven spread might fit',
			out: false
		},
		{ label: 'Scales, smooth bell', world: 'scales', replication: lowestBySet(sim, sim.main), clumping: bellLumpy, verdict: 'Too smooth', out: true }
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
			Studies that report subtypes of autism often point to replication: build the groups again from other children and see whether
			they come back. We sorted {n} autistic children into four groups by their other diagnoses, and ours came back. So did most
			surveys we simulated in which children have no subtypes at all, so replication cannot show that subtypes are real. A second
			check, clumping, does rule some things out: these children are not four types like ours, and they do not spread out in a smooth
			bell curve. Many overlapping types fit what we see.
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
			We sorted all {n} children into four groups with a latent class model, a common way to look for subtypes. A
			sorting always produces <strong>groups</strong>, whether or not children come in types; we named ours after the diagnoses
			common in each: {names[0]} ({share('weighted_share_fewer')} of autistic children in the US), {names[1]}
			({share('weighted_share_developmental')}), {names[2]} ({share('weighted_share_mental_health')}) and {names[3]}
			({share('weighted_share_both')}).<Note label="About the shares"
				>The models are fit without the survey's weights and describe the surveyed children. The shares use the weights, so they
				estimate all US autistic children aged 6 to 17 whose parent reports a current diagnosis. They round to 101%. We use four
				groups because four was the largest number whose groups all came back when the children were resampled; the fit score
				prefers eight (step 3).</Note
			>
		</p>
		<p class="prose">
			Then we checked how much the result depends on which families happened to answer. We redrew the real families at random
			{followed.resamples} times, so that some appear twice and some not at all, and sorted each redraw again. These answers were put
			in the {names[sides[0].group]} group {sides[0].count} times and in the {names[sides[1].group]} group {sides[1].count} times.
		</p>
		<FlipReplay sequence={followed.sequence} {names} />
		<p class="prose">
			The answers never changed. The label changed because these answers sit on a border between two groups: the main sorting
			itself gave them {percent(first.p)} {first.name} and {percent(second.p)} {second.name}, and each redraw moves the border a
			little. For {unsure} of all the children, the sorting is less than 80% sure of the group it gives them.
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
				Every real child, colored by group, placed by their diagnoses: across, more developmental and language diagnoses; up, more
				mental-health and behavioral ones. Ringed: the {example.count} children with ADHD and anxiety only. Eighteen yes-or-no
				answers place a child only roughly, so each dot is one random draw of where a child's answers could put them, and identical
				answers scatter. Paler dots are children the sorting is less than 80% sure about.
			</p>
		{:else if failure}
			<p role="alert">The map could not load. {failure} Reloading the page usually fixes this.</p>
		{:else}
			<p class="loading">Loading the {n} children.</p>
		{/if}
		<p class="prose">
			Subtypes are meant to be used: to decide which children are studied together, and in time what support a child is offered. A
			label that changes when nothing about the child has changed is a poor basis for either. But borders exist in any sorting, even
			of children who do come in types. In surveys we simulated (step 2 explains how), the same answers kept their usual group:
		</p>
		{#if copy}
			<ul class="keeps" aria-label="How often the ADHD-and-anxiety answers kept their usual group across 200 redraws">
				{#each [{ label: 'Real children', kept: sides[0].count, of: followed.resamples }, { label: 'Simulated, four types like ours', kept: copy.labels.four_types.row_stays, of: copy.labels.four_types.resamples }, { label: 'Simulated, scales with a smooth bell', kept: copy.labels.no_types.row_stays, of: copy.labels.no_types.resamples }] as k}
					<li>
						<span class="keep-label">{k.label}</span>
						<span class="keep-bar"><span style:width="{(100 * k.kept) / k.of}%"></span></span>
						<span class="keep-n">{k.kept} of {k.of}</span>
					</li>
				{/each}
			</ul>
		{/if}
		<p class="prose">
			So a flipping label shows how little a label means near a border. Whether types exist is a separate question, and studies
			answer it with tests.
		</p>
	</section>

	<section class="wide step" id="tests" aria-labelledby="tests-h">
		<p class="role">2 of {TOTAL}</p>
		<h2 id="tests-h">The usual test passes without types</h2>
		<p class="prose">
			The test subtype studies point to as their strongest evidence is replication, though few run it (9% of the 156 studies in one
			review): build the groups twice and score how alike the two sortings are, from 0 (no better than chance) to 1 (identical).
			Before fitting anything we set the pass mark at {MARK}.<Note label="About the score and the pass mark"
				>The score is the adjusted Rand index, which compares every pair of children and corrects for chance. 0.65 is the lower
				bound of "moderate" agreement in a widely cited guide (<a href={STEINLEY}>Steinley 2004</a>), written for agreement with a
				known true grouping; we use it for agreement between two fitted ones. The 9% is from Agelink van Rentergem and colleagues
				(2021).</Note
			>
			We ran it four ways. Two are replication on different children: groups built on 2016 to 2021 against groups built on 2022 to
			2024, and groups built on 2016 to 2024 against the 2025 survey, which we kept aside until the end. Two are easier consistency
			checks that reuse children: the children aged 6 to 11, then 12 to 17, sorted on their own and compared with the groups built
			on everyone. Our groups passed all four, scoring {list(rows.map((r) => r.real.toFixed(2)))}.
		</p>
		<p class="prose">
			Then we simulated surveys, {sets} of each kind. Each is the size of the real survey and matches it in how common each
			diagnosis is, which diagnoses go together, and how both change with age and survey year. Only how the children are built
			differs:
		</p>
		<ul class="prose defs">
			<li>
				<strong>Four types like ours</strong>: our four-group model, fitted separately for each age band (6 to 11, 12 to 17) and
				survey era (2016 to 2021, 2022 on), and treated as true. Each child belongs to one type, and children of a type share its
				rates of each diagnosis.
			</li>
			<li>
				<strong>Many overlapping types</strong>: the same with eight groups, the best-fitting number among models with groups.
				Their borders overlap, so many children sit between groups.
			</li>
			<li>
				<strong>Scales</strong>: no groups at all. Every child has more or less of a few things, the way people vary in height
				without coming in "tall" and "short" kinds. These surveys use four scales, again fitted for each age band and era, and
				spread the children along them in a smooth bell curve.
			</li>
		</ul>
		<p class="look">
			What to look for: the black bars are the real children; open circles are surveys with scales; squares are surveys with four
			types; triangles are surveys with eight. Slide the pass mark and watch the counts.
		</p>
		<ChecksChart {rows} {lowest} fixed={MARK} />
		<p class="prose">
			All four tests passed: {list(worlds.map((w) => `${w.pass} of ${w.sets} surveys ${w.short}`))}. If autistic children had no
			types at all, a study running these tests would see a pass about {percent(noTypesPass / sets)} of the time, nearly as often as
			with four types. So passing tells you very little. A stricter mark does not help: raise it until our own groups fail, and
			{stillPassKind(sim.main)} of the {sets} scales surveys still pass.<Note label="More on the replication results"
				>The closer we made the scales surveys to the real one, the more often they passed:{#if ladder}&nbsp;{ladder.two} of {sets} with
					two scales, {ladder.four} with four, {noTypesPass} with four that change with age and era.{/if} At the stricter mark
				({realLowest.toFixed(3)}, just above the real children's lowest score), {stillPassKind(sim.types_main)} four-type surveys and
				{eight ? stillPassKind('eight_types_age_year') : 0} eight-type surveys also pass. Eight overlapping types pass less often than
				scales, so the real children's pass is weak evidence against them. On every test the real children score low within every
				kind's range; on ages 6 to 11 they beat only {list(worlds.map((w) => `${w.beats[rows[2].key]} ${w.short}`))}. Full ranks are on
				<a href={evidence('replication')}>Evidence</a>.</Note
			>
		</p>
	</section>

	<section class="wide step" id="apart" aria-labelledby="apart-h">
		<p class="role">3 of {TOTAL}</p>
		<h2 id="apart-h">What tells them apart</h2>
		<p class="prose">
			If children came in four types like ours, most would pile up at four spots on the scales, with few in between. Drawn without
			forcing a bell curve, that is what you see:
		</p>
		<SpreadPanels spread={extras.spread} show={['four_scales', 'real', 'four_types']} />
		<p class="caption">
			The spread of children along the two scales, estimated with no assumed shape; darker squares hold more children. The two
			simulated panels are one survey each from simpler versions that do not change with age and era.
		</p>
		<p class="prose">
			We gave every survey a <strong>clumping score</strong>: how much better its answers fit when the spread may take any shape,
			lumps included, than when it must be one smooth bell. Higher means more clumped; the real children score
			{Math.round(realLumpy)}.<Note label="How the clumping score is computed"
				>The spread is a nonparametric maximum likelihood estimate on a grid, with the scales held as fitted, and the score is its
				gain in log-likelihood over a bell curve. Yes-or-no answers make the estimate somewhat lumpy even for smooth data, so the
				score means something only beside the same score for simulated surveys. Clumping takes longer to score than replication,
				so there are 50 surveys of each kind here.</Note
			>
			Here is every kind of simulated survey on both checks, including two kinds we built only for clumping: six overlapping types,
			and scales whose spread is a blurred copy of the real children's own lopsided one.
		</p>
		<TwoChecks kinds={twoChecks} real={{ replication: realLowest, clumping: realLumpy }} passMark={MARK} />
		<p class="prose">
			Replication cannot tell the kinds apart; clumping can. Four types like ours pile up far more than the real children. Scales
			with a smooth bell pile up less: none of the {bellLumpy.length} reaches {Math.round(realLumpy)}. Six or eight overlapping types
			land around the real children. Scales with an uneven spread pile up more than the real children when the spread is copied from
			theirs, so some spread between that and a smooth bell might fit, but we could not pin down which.<Note
				label="How much the clumping comparison depends on how it is made"
				>The scales surveys' range moves with how they are built: {range(shape('continuum'))} with two scales, {range(noTypesLumpy)}
				with four, {range(bellLumpy)} with four that change with age and era. Measured on four scales instead of two, the
				blurred-copy surveys mostly fall below the real children
				{#if direct}({direct.smooth.filter((x) => x >= direct.real).length} of {direct.smooth.length} reach them){/if}, the opposite of
				what they do on two. Two results hold on every version we ran: four types like ours are too clumped, and a smooth bell is too
				smooth.</Note
			>
		</p>
		<p class="prose">
			One more check, fit, scores how well each model describes the 18 answers with a penalty for every number it must estimate
			(the Bayesian information criterion; a difference of 10 is usually called very strong). Four scales fit better than every
			number of groups from 1 to 12: better than our four groups by {gapFour} and than the best, eight, by {fitGap}.<Note
				label="About the fit score"
				>Lower is better: four scales {Math.round(scalesBic).toLocaleString('en-US')}, eight groups
				{Math.round(bestGroups.bic).toLocaleString('en-US')}, four groups {Math.round(fourGroups.bic).toLocaleString('en-US')}. Nine to
				twelve groups score worse than eight. The threshold is from Kass and Raftery (1995). Adding one group on top of two scales
				improves the fit score by 7 (a log-likelihood gain of 17), short of very strong, and more groups do not help.</Note
			>
			But the scales model it favors assumes a smooth bell, which clumping rules out, and many groups can imitate scales. So fit
			confirms that four types like ours are a poor description and cannot choose among the rest.
		</p>
		<p class="prose">
			The grouping we do see could also come from how diagnoses are given: who is evaluated, by whom, and how many diagnoses one
			visit produces depend on access and money as well as on the child. One survey of yes-or-no diagnoses cannot separate these.
		</p>
	</section>

	<section class="wide step" id="meaning" aria-labelledby="meaning-h">
		<p class="role">4 of {TOTAL}</p>
		<h2 id="meaning-h">What it means</h2>
		<p class="prose conclusion">
			These children are not four types like ours, and they do not spread out in a smooth bell. Many overlapping types fit what we
			see; scales with an uneven spread might too. That does not mean autism has no subtypes: yes-or-no diagnoses reported by
			parents may be unable to show subtypes even where they exist. And a scale built from diagnoses only counts how many a child has
			been given. It says nothing of strengths, needs, or what a child's life is like.
		</p>
		<p class="prose">
			What does matter now is the differences between children, wherever the borders fall. In the group with both kinds of
			diagnoses, {percent(care[3].share)} of children went without health care they needed in the past year, against
			{percent(care[0].share)} in the group with the fewest.<Note label="About these rates"
				>Weighted to US autistic children, with 95% intervals of {percent(care[3].low)} to {percent(care[3].high)} and
				{percent(care[0].low)} to {percent(care[0].high)}. They are not adjusted for insurance or income.</Note
			>
			Along the scales the pattern is the same: the more mental-health and behavioral diagnoses, the more often care was missed. That
			is a reason for clinics and insurers to look at access to care for these children, and it needs no subtype.
		</p>
		<h3>What a label is worth</h3>
		<p class="prose">
			We predicted three answers no model saw, for the {data.numbers.children_2025.value.toLocaleString('en-US')} children in the 2025
			survey: whether the parent rates the child's autism as severe, whether the child went without needed care, and whether they
			went to an emergency room. Each prediction was scored against a model that knows only how many diagnoses a child has. Knowing
			a child's group did worse than that count on {word(groupWorse)} of the three, and better by {groupBest.toFixed(1)}% on the
			other. A child's place on the two scales beat the group label on {scalesBetter === 3 ? 'all three' : `${word(scalesBetter)} of the three`}.<Note
				label="How prediction was scored"
				>Models were fit on 2016 to 2024 and scored by log loss on the 2025 children, as a percent improvement over the count of
				diagnoses. None of the models predicts these answers well; the scale positions also lose to the count on emergency visits.
				Details are on <a href={evidence('outcomes')}>Evidence</a>.</Note
			>
		</p>
		<h3>The four subtypes in the news</h3>
		<p class="prose">
			In 2025 a <a href={LITMAN}>study in Nature Genetics</a> by Litman and colleagues reported four autism subtypes from far richer
			data: detailed questionnaires about each child, and genetic tests. Its four are described much like ours: one with social and
			behavioral challenges and few developmental delays, like our {names[2]} group; one with developmental delays, like our
			{names[1]} group; one with milder challenges throughout, like our group with {names[0]}; and one broadly affected, like our
			group with both. Our four sit at the four corners of the two scales, which is where cutting children on two scales would put
			four groups, so the resemblance cannot tell types from scales.
		</p>
		<p class="prose">
			Their subtypes were checked mainly by refitting on half the children and by replication in a second group of children, the
			kinds of test that pass here without types. They compared their results with shuffled data, which has neither types nor
			scales, but not with children on scales. Their genetic differences between subtypes are evidence of a kind we have nothing
			like, and we did not reanalyze their data. Running their checks against simulated children on scales, matched to their data,
			would settle the question this page leaves open for them.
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
	.keeps {
		list-style: none;
		padding: 0;
		margin: 1rem 0 1.25rem;
		max-width: 40rem;
		font-size: var(--step--1);
		font-variant-numeric: tabular-nums;
	}
	.keeps li {
		display: grid;
		grid-template-columns: 15rem minmax(0, 1fr) 6rem;
		gap: 0.75rem;
		align-items: center;
		padding: 0.2rem 0;
	}
	.keep-bar {
		height: 0.7rem;
		background: var(--rule);
	}
	.keep-bar span {
		display: block;
		height: 100%;
		background: var(--ink);
	}
	@media (max-width: 40rem) {
		.keeps li {
			grid-template-columns: minmax(0, 1fr) 5.5rem;
		}
		.keep-bar {
			grid-column: 1 / -1;
			grid-row: 2;
		}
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
