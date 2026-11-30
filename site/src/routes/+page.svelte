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
	import SpreadPanels from '#lib/components/SpreadPanels.svelte';
	import StoryGuide from '#lib/components/StoryGuide.svelte';
	import { loadData, type Children, type Profiles } from '#lib/data.ts';
	import { lowestBySet, position, realBeats, simulationRows } from '#lib/evidence.ts';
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
	const lowest = $derived({ none: lowestBySet(sim, sim.main), types: lowestBySet(sim, 'four_types') });
	const sets = $derived(sim.kinds[sim.main].sets);
	const passAll = (values: number[], mark: number) => values.filter((v) => v >= mark).length;
	const noTypesPass = $derived(passAll(lowest.none, MARK));
	const typesPass = $derived(passAll(lowest.types, MARK));
	const simpler = $derived(
		Object.keys(sim.kinds)
			.filter((k) => k.startsWith('no_types') && k !== sim.main)
			.map((k) => passAll(lowestBySet(sim, k), MARK))
			.sort((a, b) => a - b)
	);
	const realLowest = $derived(Math.min(...rows.map((r) => r.real)));
	const stillPass = $derived(passAll(lowest.none, realLowest + 0.0005));
	const beats = $derived(realBeats(sim, sim.main));
	const lowEnd = $derived(rows.filter((r) => beats[r.key] < sets / 4));
	const belowTypes = $derived(rows.filter((r) => position(r.real, r.fourGroups) === 'below'));
	const notBelow = $derived(rows.filter((r) => position(r.real, r.fourGroups) !== 'below'));
	const typesBeaten = (r: (typeof rows)[number]) => r.fourGroups.filter((v) => v > r.real).length;

	// Lumpiness: the picture's two scales, with the four-scale sets as the no-type comparison.
	const lumpy = (key: string) => extras.lumpiness[key] as number[];
	const shape = (kind: string) => data.evidence.shape.filter((r) => r.data === kind).map((r) => r.improvement);
	const noTypesLumpy = $derived(lumpy('four_scales'));
	const typesLumpy = $derived(shape('classes'));
	const realLumpy = $derived(extras.lumpiness.real);
	const range = (values: number[]) => `${Math.round(Math.min(...values))} to ${Math.round(Math.max(...values))}`;
	const kinds = $derived([
		{ label: 'Simulated, no types', values: noTypesLumpy, color: WORLD.scales },
		{ label: 'Simulated, four types', values: typesLumpy, color: WORLD.types, square: true }
	]);
	const direct = $derived(sim.direct);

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
		<h1>Our autism subtypes passed the usual tests. So did children with no subtypes.</h1>
		<p class="standfirst">
			We sorted {n} autistic children into four groups, and the tests subtype studies rely on said the groups were real. They
			said the same about {noTypesPass} of {sets} sets of computer-made children with no groups in them at all.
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
			{unsure} of all the children, the sorting is less than 80% sure of the group it gives them.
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
				12 to 17) and survey era (2016 to 2021, 2022 onward). Simpler versions, with two or four scales and no age or year
				changes, pass a little less often ({simpler.join(' and ')} of {sets}): see <a href={evidence('replication')}>Evidence</a>.</Note
			>
			We also made {sim.kinds.four_types.sets} sets from our four groups, treated as four true types.
		</p>
		<p class="look">
			What to look for: the black bars are the real children; each open circle is one set with no types. Then slide the pass mark
			and watch the three counts.
		</p>
		<ChecksChart {rows} {lowest} fixed={MARK} />
		<p class="prose">
			At our mark the real children pass all four tests, and so do {noTypesPass} of the {sets} sets with no types. So a pass does not
			show that children come in types. A stricter mark does not help: raise it just past the real children's lowest score,
			{realLowest.toFixed(3)}, and they fail, while {stillPass} of the {sets} sets with no types still pass.
		</p>
		<p class="prose">
			The scores themselves do say something. Against the sets with no types, the real children fall within the range on every test,
			though toward the low end on {lowEnd.length} of the {rows.length}. Against the sets built from four true types they fall short:
			on {belowTypes.length} of the {rows.length} tests they scored below all {sim.kinds.four_types.sets}{#if notBelow.length === 1}, and
				on the other, below {typesBeaten(notBelow[0])} of them{/if}. If these children came in our four types, their groups would come back
			more reliably than they do.<Note label="The scores, test by test"
				>Real children's score, and how many of the {sets} sets with no types it beats: {rows
					.map((r) => `${r.label.toLowerCase()}, ${r.real.toFixed(2)}, beats ${beats[r.key]}`)
					.join('; ')}. The other items on the field's checklist are on <a href={evidence('checklist')}>Evidence</a>.</Note
			>
		</p>
	</section>

	<section class="wide step" id="apart" aria-labelledby="apart-h">
		<p class="role">4 of {TOTAL}</p>
		<h2 id="apart-h">What does tell types from scales</h2>
		<p class="prose">
			Draw the children again without forcing them into one smooth cloud, and the sets stop looking alike. Children who come in types
			pile up in a few places. Children who vary along scales spread out.<Note label="How these are drawn"
				>The spread of positions is estimated without assuming a bell curve (a nonparametric maximum likelihood estimate on a grid),
				with the scales held as fitted. Darker squares hold more children.</Note
			>
		</p>
		<SpreadPanels spread={extras.spread} show={['four_scales', 'real', 'four_types']} />
		<p class="prose after-figure">
			We measured how much each set piles up. The real children are far from the sets built from four types, which pile up nearly
			twice as much. They are close to the sets with no types, and a little above every set we made from smooth scales. So scales explain
			most of the pattern, and perhaps not all of it.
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
			We cannot say whether the leftover is real, or what it is. It could be one or two small clusters of children inside a mostly smooth spread; models
			that combine scales with a few groups fit these answers slightly better than scales alone, and that mix may be the honest
			description.<Note label="The numbers"
				>On the two scales drawn here: no-type sets {range(noTypesLumpy)}, real children {Math.round(realLumpy)}, four-type sets
				{range(typesLumpy)}.{#if direct}&nbsp;Measured directly on four scales: real children {Math.round(direct.real)}; sets from smooth
					bell-shaped scales {range(direct.bell)}, none reaching it; sets drawn from a blurred copy of the real children's own spread
					{range(direct.smooth)}, of which {direct.smooth.filter((x) => x >= direct.real).length} of {direct.smooth.length} reach
					it. So the leftover is small and not certain.{/if}
				A model with scales and groups together is on <a href={evidence('mixture')}>Evidence</a>.</Note
			>
			It could also come from how diagnoses are given: who is evaluated, by whom, and how many diagnoses one visit produces depend on
			access and money as well as on the child. Yes-or-no diagnoses from one survey cannot separate these.
		</p>
	</section>

	<section class="wide step" id="meaning" aria-labelledby="meaning-h">
		<p class="role">5 of {TOTAL}</p>
		<h2 id="meaning-h">What it means</h2>
		<p class="prose conclusion">
			On these data, passing the usual tests did not show that autistic children come in types, and scales describe their diagnoses
			better than groups do. It does not show that there are no subtypes: yes-or-no diagnoses reported by parents may be unable to
			show subtypes even if they exist. A scale built from diagnoses is also a kind of sorting, and it only counts how many diagnoses
			a child has been given. It says nothing of strengths, needs, or what a child's life is like.
		</p>
		<h3>The four subtypes in the news</h3>
		<p class="prose">
			In 2025 a <a href={LITMAN}>study in Nature Genetics</a> (Litman and colleagues) reported four autism subtypes from far richer
			data: detailed questionnaires about each child and genetic tests. Its subtypes were checked mainly by refitting on half the
			children and by replication in a second group of children, the same kinds of tests this page shows can pass when there are no
			types. That study compared its results with shuffled data, which has neither types nor scales, but not with children who vary
			along scales. So its subtypes are not disproved, and not settled on this point. Its genetic differences between subtypes are
			evidence of a kind ours has nothing like, and we did not reanalyze it.
		</p>
		<h3>What to do with this</h3>
		<p class="prose">
			For researchers: before reading a passed test as support for subtypes, run the same test on data made with no subtypes, and
			report both. <a href={evidence('recipe')}>The recipe</a> and every number are on the Evidence page.
		</p>
		<p class="prose">
			For autistic readers: this study is about what parents told a survey, and no autistic person helped shape it. A group on this
			page summarizes a list of diagnoses; it is not a kind of person. Research that sorts autistic people into types should have to
			show that its types would not appear just as neatly among people who vary smoothly, and it should ask autistic people what the
			sorting is for.
		</p>
		<p class="prose">
			The differences between groups are still differences between real children, and some matter now. In the group with both kinds
			of diagnoses, {percent(care[3].share)} of children went without health care they needed in the past year, against
			{percent(care[0].share)} in the group with the fewest. The same gap appears along the scales: the more mental-health and
			behavioral diagnoses, the more often care was missed. That is a reason for clinics and insurers to look at access for these
			children, and it needs no subtype.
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
