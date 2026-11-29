<script lang="ts">
	import { onMount } from 'svelte';
	import ChildMap from '#lib/components/ChildMap.svelte';
	import FitBars from '#lib/components/FitBars.svelte';
	import Checklist from '#lib/components/Checklist.svelte';
	import GroupRates from '#lib/components/GroupRates.svelte';
	import KindStrip from '#lib/components/KindStrip.svelte';
	import OutcomePanels from '#lib/components/OutcomePanels.svelte';
	import ProbabilityBar from '#lib/components/ProbabilityBar.svelte';
	import ProfileRow from '#lib/components/ProfileRow.svelte';
	import ReplicationStrip from '#lib/components/ReplicationStrip.svelte';
	import SortedPanels from '#lib/components/SortedPanels.svelte';
	import StoryGuide from '#lib/components/StoryGuide.svelte';
	import TwoPictures from '#lib/components/TwoPictures.svelte';
	import { loadData, type Children, type Profiles } from '#lib/data.ts';
	import { checkRows, improvementOverCount, position } from '#lib/evidence.ts';
	import { resolve } from '$app/paths';
	import { percent, WORLD } from '#lib/groups.ts';

	let { data } = $props();

	const REPO = 'https://github.com/Naalu/nsch-autism-subtypes';
	const AGELINK = 'https://doi.org/10.1016/j.cpr.2021.102033';
	const LITMAN = 'https://doi.org/10.1038/s41588-025-02224-z';

	const steps = [
		{ id: 'pictures', label: 'Types or scales?' },
		{ id: 'groups', label: 'Our four groups' },
		{ id: 'tests', label: 'They mostly pass' },
		{ id: 'simulated', label: 'So do most children with no types' },
		{ id: 'difference', label: 'What can tell them apart' },
		{ id: 'meaning', label: 'What it means' }
	];

	const extras = $derived(data.extras);
	const MARK = $derived(extras.pass_mark);
	const n = $derived(data.numbers.children.value.toLocaleString('en-US'));
	const example = $derived(data.context.example);
	const [first, second] = $derived(
		example.class_probabilities
			.map((p, group) => ({ p, group, name: data.model.classes[group].short_name }))
			.sort((a, b) => b.p - a.p)
	);

	const rows = $derived(checkRows(data.evidence.replication));
	const KMEANS = 'second method (k-means)';
	const replication = $derived(rows.filter((r) => r.key !== KMEANS));
	const kmeans = $derived(rows.find((r) => r.key === KMEANS)!);
	const noTypes = $derived(extras.pass_counts.no_types);
	const types = $derived(extras.pass_counts.four_types);
	const allFour = $derived({ none: noTypes['all four'], types: types['all four'] });
	const above = (r: { real: number; noGroups: number[] }) => r.noGroups.filter((v) => v < r.real).length;
	const counts = $derived(
		Object.fromEntries(
			replication.map((r) => [
				r.key,
				`No types: ${noTypes[r.key][0]} of ${noTypes[r.key][1]} sets pass; the real children score above ${above(r)}. Four types: ${types[r.key][0]} of ${types[r.key][1]} pass.`
			])
		)
	);
	const belowTypes = $derived(replication.filter((r) => position(r.real, r.fourGroups) === 'below'));
	const noTypeTop = $derived(
		Math.round(Math.max(...['two_scales', 'three_scales', 'four_scales', 'smooth'].flatMap((k) => (extras.lumpiness[k] as number[] | undefined) ?? [])))
	);
	const strict = $derived(extras.thresholds.find((t) => t.mark === 0.8)!);
	const two = (v: number) => v.toFixed(2);

	const lumpy = (key: string) => extras.lumpiness[key] as number[];
	const kinds = $derived([
		{ label: 'Simulated: two scales, no types', values: lumpy('two_scales'), color: WORLD.scales },
		{ label: 'Simulated: three scales, no types', values: lumpy('three_scales'), color: WORLD.scales },
		{ label: 'Simulated: four scales, no types', values: lumpy('four_scales'), color: WORLD.scales },
		{ label: 'Simulated: four types', values: lumpy('four_types'), color: WORLD.types, square: true }
	]);
	const fourScaleTop = $derived(Math.round(Math.max(...lumpy('four_scales'))));

	const gains = $derived(
		Object.fromEntries(
			['severity', 'forgone_care', 'er_visits'].map((o) => {
				const found = improvementOverCount(data.outcomes.heldout_2025, o);
				const of = (m: string) => found.find((r) => r.model === m)!.percent;
				return [o, { label: of('class'), scores: of('factor scores'), all: of('all 18 flags') }];
			})
		)
	);
	const age = $derived(extras.group_ages);
	const names = $derived(data.model.classes.map((c) => c.short_name));

	let map = $state<{ children: Children; profiles: Profiles } | null>(null);
	let failure = $state<string | null>(null);
	let colorBy = $state('group');
	const views = [
		{ value: 'group', label: 'Group' },
		{ value: 'adhd', label: 'ADHD' },
		{ value: 'speech', label: 'Speech or language disorder' }
	];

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
		<h1>Our four groups of autistic children passed most of the standard checks for subtypes. So did most simulated children with no types at all.</h1>
		<p class="standfirst">Continuous scales describe their reported diagnoses better than groups do, with something left over that smooth scales do not explain.</p>
		<p class="lede prose">
			Each panel below is {n} children sorted into four groups by the same method, one widely used to look for subtypes of
			autism. One panel is the real children in a national survey. The other two are sets of simulated children, generated by
			computer: one set built with no types in it, one built from four. A square is a place on two scales of diagnoses; its
			color is the group most children there were sorted into.
		</p>
		<SortedPanels sets={extras.sorted} />
		<p class="aside">
			All three are drawn by the same model of two scales, which gives any data one overall cloud. What the sorting adds is the
			four colors, and it adds them just as neatly to children with no types.
		</p>
		<div class="found">
			<p><strong>What we tested.</strong> Whether the checks used to show that subtypes are real can tell real types from none.</p>
			<p>
				<strong>What happened.</strong> Our four groups passed. So did {allFour.none[0]} of {allFour.none[1]} sets of simulated
				children with no types, and all {allFour.types[1]} sets built from four types.
			</p>
			<p>
				<strong>What it means.</strong> Passing does not show that children come in types. We found no good evidence that these
				children do: continuous scales describe their diagnoses better than any number of groups.
			</p>
		</div>
		<p class="byline">
			By Chris Reger and Haley Berger, graduate students at Northern Arizona University, for a course in unsupervised learning. A
			class project, not peer reviewed; pass marks were fixed before any model was fit, and analyses added afterwards are marked.
			<a href={resolve('methods/')}>Methods and glossary</a>, <a href="{REPO}/tree/main/paper">paper</a>, <a href={REPO}>code</a>.
		</p>
	</section>

	<section class="wide why">
		<p class="prose">
			Subtypes of autism are proposed as a way to guide research and, in time, care: which children are studied together, and
			eventually what support a child is offered. If a subtype is only a slice of a continuous spread, both can go wrong. A
			<a href={AGELINK}>2021 review of 156 subtyping studies</a> (Agelink van Rentergem and colleagues) found that few of them
			check whether their subtypes hold up. We asked a further question: when the checks are run, what do they show? A
			<a href={LITMAN}>2025 study of four subtypes</a> drew wide coverage; it used detailed trait measures and genetics, and we did
			not test it. We tested the checks, on the diagnoses parents report.
		</p>
	</section>

	<StoryGuide {steps} />

	<section class="wide step" id="pictures" aria-labelledby="pictures-h">
		<p class="role">Step 1 of 6. The two pictures this page compares.</p>
		<h2 id="pictures-h">Types or scales?</h2>
		<p class="prose">
			A sorting method always returns groups when you ask for them. Ask for four and you get four, whether or not the children come
			in four kinds. So finding groups settles nothing. The question is which of two pictures the children are, and as the panels
			above show, a picture of sorted children cannot say.
		</p>
		<TwoPictures />
		<p class="prose">
			These are diagrams of two ideas, not data. A <strong>group</strong> is what a sorting method produces. A
			<strong>type</strong> is a kind of child that exists whether or not anyone sorts.
		</p>
		<h3>The data: 18 yes-or-no answers per child</h3>
		<p class="prose">
			The National Survey of Children's Health asks parents which of 18 conditions a doctor or other provider has diagnosed in
			their child. This is one child's row of answers, which {example.count} children happen to share. We will follow it down the
			page.
		</p>
		<div class="example">
			<ProfileRow answers={example.answers} conditions={data.model.conditions} />
		</div>
		<p class="aside">
			Every answer is a parent's report, in the survey's wording. No autistic person answered for themselves.
			<a href="{resolve('methods/')}#data">How a diagnosis is counted</a>.
		</p>
	</section>

	<section class="wide step" id="groups" aria-labelledby="groups-h">
		<p class="role">Step 2 of 6. What the sorting produces when asked for four.</p>
		<h2 id="groups-h">Our four groups</h2>
		<p class="prose">
			We sorted the children with <a href="{resolve('methods/')}#g-lca">latent class analysis</a>, a method built for yes-or-no answers and common in subtype studies (statisticians call it a mixture model). It gives each
			child a probability of belonging to each group. It has to be told how many groups to find. We used four, the largest number
			at which every group stayed intact when the sample was redrawn; step 3 explains that test.
		</p>
		<p class="look">
			What to look for: two sets of diagnoses, each either common or rare in a group. Two switches make four combinations.
		</p>
		<GroupRates model={data.model} />
		<p class="prose after-figure">
			"Fewer reported diagnoses" does not mean none, or mild: about four in ten children in that group have a reported ADHD
			diagnosis. The groups also differ in age. Children in the {names[2]} group average {age.by_group[2].mean_age.toFixed(1)} years
			and those in the {names[1]} group {age.by_group[1].mean_age.toFixed(1)}; diagnoses such as depression are added as children
			get older, so a group may partly be a stage.
		</p>

		<h3>Where the children sit</h3>
		<p class="look">
			What to look for: where the sorting put each child, and how the colors blend where they meet. The single cloud is not a
			finding: the model that places the dots assumes one. Children the sorting could not place with confidence are drawn faint.
		</p>
		{#if failure}
			<p role="alert">The map could not load. {failure} Reloading the page usually fixes this.</p>
		{:else if !map}
			<p class="loading">Loading the {n} children.</p>
		{:else}
			<div class="controls" role="group" aria-labelledby="color-by">
				<span id="color-by">Color the children by</span>
				{#each views as view}
					<button type="button" aria-pressed={colorBy === view.value} onclick={() => (colorBy = view.value)}>{view.label}</button>
				{/each}
			</div>
			<p class="hint">
				{#if colorBy === 'group'}
					Across: more reported developmental and language diagnoses. Up: more reported mental-health and behavioral diagnoses.
				{:else}
					Dark dots are children with this diagnosis reported; pale dots are children without it.
				{/if}
			</p>
			<ChildMap children={map.children} profiles={map.profiles} model={data.model} {colorBy} label="Map of {n} autistic children" />
			<p class="caption">
				A position summarizes which diagnoses are reported for a child. It is not a measure of severity, of ability or of the
				child, and it is uncertain: 18 yes-or-no answers place a child only roughly, so each dot is one of the positions the
				answers allow. The percentages are each group's estimated share of US children aged 6 to
				17 whose parent reports a current autism diagnosis.
			</p>
		{/if}

		<h3>The row we are following</h3>
		<p class="prose">
			ADHD and anxiety, shared by {example.count} children. The model cannot decide which group these answers belong to: {first.name}
			at {percent(first.p)}, {second.name} at {percent(second.p)}.
		</p>
		<div class="bar">
			<ProbabilityBar probabilities={example.class_probabilities} groups={data.model.classes} />
		</div>
		<p class="prose">That split is the model's uncertainty about a set of answers. It does not describe any one of those children.</p>
	</section>

	<section class="wide step" id="tests" aria-labelledby="tests-h">
		<p class="role">Step 3 of 6. Whether the groups pass the field's checklist.</p>
		<h2 id="tests-h">They mostly pass</h2>
		<p class="prose">
			The 2021 review drew up a checklist of ways to show that groups are more than an accident of one sample and one method. We
			fixed our pass marks before fitting any model. Two terms:
		</p>
		<ul class="prose terms">
			<li>
				<a href="{resolve('methods/')}#g-agreement"><strong>Agreement</strong></a>: sort the same children twice, once with a model
				built from other children (earlier survey years, say), and score how alike the two sortings are, corrected for chance
				(the adjusted Rand index). 0 is no better than chance, 1 is identical. Our pass mark is {MARK}; values from 0.65 to 0.8
				are conventionally read as moderate agreement.
			</li>
			<li>
				<a href="{resolve('methods/')}#g-resampling"><strong>Resampling</strong></a>: redraw the sample at random 200 times and
				sort again. A group passes if mostly the same children land in it each time (an average overlap, the Jaccard index, of
				0.75 or more).
			</li>
		</ul>
		<Checklist numbers={data.numbers} />
		<p class="prose">
			The groups pass the two checks on which subtype claims usually rest, replication in a second sample and stability under
			resampling, and fail or half-pass others. By the usual standard a subtype study would stop here: four groups in a national
			sample that come back in later survey years and in a new survey.
		</p>
	</section>

	<section class="wide step" id="simulated" aria-labelledby="simulated-h">
		<p class="role">Step 4 of 6. Whether passing means anything.</p>
		<h2 id="simulated-h">So do most children with no types</h2>
		<p class="prose">
			Passing means something only if children without types would fail. So we had a computer generate survey answers for
			children who do not exist: every real child was given a new row of 18 answers drawn at random from a model fitted to the real answers. One model has
			two continuous scales and no types anywhere (a latent trait model). The other is our four groups, treated as four real
			types. Each simulated child keeps the real child's age and survey year, only so that the checks split the simulated children
			the way they split the real ones; simulated answers do not depend on either. We made {allFour.none[1]} sets from each and ran the same checks on every set.
		</p>
		<p class="look">
			What to look for: the blue circles are sets with no types. Most sit right of the dashed pass mark, in the same stretch as the
			black bar for the real children.
		</p>
		<ReplicationStrip
			rows={replication}
			passLine={{ value: MARK, label: `Pass mark, ${MARK}` }}
			notes={counts}
			bands={false}
			note="Agreement between two sortings of the same children: 0 is no better than chance, 1 is identical. The axis starts at 0.4. Each mark is one simulated set."
		/>
		<p class="prose">
			Most sets with no types pass: {allFour.none[0]} of {allFour.none[1]} pass all four of these checks. So a pass cannot show
			that children come in types.
		</p>
		<p class="prose">
			The scores say more than the pass mark does. On {belowTypes.length} of the {replication.length} checks the real children
			score below every one of the four-type sets: if these children came in our four types, their groups should replicate better
			than they do. On the two age checks the real children also score below nearly every no-type set, so neither simulation
			matches them there; real answers change with age, and simulated ones do not.
		</p>
		<p class="aside">
			A fifth check, sorting with a second method (k-means), is one our groups failed in step 3. Sets built from four types fail
			it too ({types[KMEANS][0]} of {types[KMEANS][1]} pass), so it says nothing either way. Resampling was run on one no-type set,
			which also passed. The checks on outcomes and on diagnoses ever given could not be simulated.
		</p>
	</section>

	<section class="wide step" id="difference" aria-labelledby="difference-h">
		<p class="role">Step 5 of 6. Measurements on which the pictures give different answers.</p>
		<h2 id="difference-h">What can tell them apart</h2>
		<p class="prose">
			The scores in step 4 do carry a hint. At a stricter mark of 0.8, only {percent(strict.no_types)} of no-type sets pass all
			four checks while {percent(strict.four_types)} of four-type sets do, and there our groups fail. We added that mark after
			seeing the results, so we treat it as a hint. A direct look is better.
		</p>
		<h3>How much children pile up</h3>
		<p class="prose">
			If children come in types, they pile up at a few places on the scales. If they do not, they spread out. <strong
				>Lumpiness</strong
			> measures the piling up: how much better the answers are explained when children may sit anywhere than when they must
			follow a smooth bell curve (a difference in log-likelihood). It can be measured without drawing a picture.
		</p>
		<p class="look">
			What to look for: the black line is the real children. Blue circles are sets with no types, built from two, three or four
			scales. Amber squares are sets built from four types.
		</p>
		<KindStrip rows={kinds} real={extras.lumpiness.real} max={250} ticks={[0, 50, 100, 150, 200, 250]} realLabel="Real children:" />
		<p class="prose after-figure">
			The real children are far less lumpy than four types would be. They are lumpier than two smooth scales, and most of that
			is accounted for when diagnoses go together in more ways than two scales describe: sets with four scales and no types
			come close. But no set with no types, of any kind we tried, reached the real children (the highest scored {noTypeTop},
			against {Math.round(extras.lumpiness.real)}). Something is left over that smooth scales do not explain.
			<a href="{resolve('methods/')}#spread">The pictures behind these numbers</a> are on the Methods page.
		</p>

		<h3>Which model fits the answers better</h3>
		<p class="look">What to look for: every model with groups fits worse than every model with scales, by a wide margin.</p>
		<FitBars evidence={data.evidence} scales={extras.scales_bic} />
		<p class="prose after-figure">
			Four scales fit best: mental health; developmental and language; and two smaller ones for medical and for hearing and
			vision conditions. The groups compared here allow no variation within a group, which is how subtype studies usually fit
			them; a model with both scales and groups improved only slightly on scales alone.
		</p>
	</section>

	<section class="wide step" id="meaning" aria-labelledby="meaning-h">
		<p class="role">Step 6 of 6. The answer, what the groups add, and what this cannot say.</p>
		<h2 id="meaning-h">What it means</h2>
		<p class="prose conclusion">
			We found no good evidence that these children come in types. Continuous scales fit their reported diagnoses better than any
			number of groups, and scales alone reproduce most, though not all, of the clumping we see. So types are not ruled out. The
			standard tests would have passed our four groups either way.
		</p>
		<p class="prose">
			And the row we followed? For the {example.count} children with ADHD and anxiety, the label was a coin toss between two
			groups. A place on the scales is uncertain too, but it does not have to choose: those answers sit low on the developmental
			scale and in the middle of the mental-health one.
		</p>

		<h3>What the groups add, and what they do not</h3>
		<p class="look">
			What to look for: the groups differ on answers the sorting never saw (left). Each answer follows one of the two scales: the
			parent's severity rating rises with developmental diagnoses, and going without care rises with mental-health diagnoses.
		</p>
		<OutcomePanels outcomes={extras.outcomes} model={data.model} />
		<p class="prose after-figure">
			So the groups carry real information, and it is the scales' information. Going without needed care is a failure of
			access, and a quarter of the children in one group went without. But the label is a coarse copy of what it summarizes. We
			predicted each answer for the 2025 children and measured the error (log loss) against a guess that knows only how many
			diagnoses a child has. For the severity rating the group label cut the error by {gains.severity.label.toFixed(1)}%, the two
			scale positions by {gains.severity.scores.toFixed(1)}% and all 18 answers by {gains.severity.all.toFixed(1)}%. For the other
			two answers the label did no better than the count. None of these predicts well.
		</p>

		<h3>What to take from this</h3>
		<div class="readers">
			<div>
				<h4>If you are autistic</h4>
				<p>
					This is a study of what parents told a survey about children. No autistic person supplied any of it, and the survey
					asked only about diagnoses. A group here is a summary of a row of answers, not a kind of person. When research sorts
					autistic people into types, a fair question is whether its checks would have failed on people with no types.
				</p>
			</div>
			<div>
				<h4>If you are a parent</h4>
				<p>
					Nothing here can tell you which group a child is in, and the rates above are averages that predict nothing certain for
					one child. If someone gives your child a type, a fair question is what it changes about support that the list of
					diagnoses does not already say.
				</p>
			</div>
			<div>
				<h4>If you work with autistic children</h4>
				<p>
					In these data the list of diagnoses was the information; the group label added almost nothing to it. A short list is not
					evidence that a child needs less: fewer reported diagnoses can mean less access to diagnosis, which we did not test.
				</p>
			</div>
			<div>
				<h4>If you do or read this research</h4>
				<p>
					Groups that replicate and hold up under resampling are not evidence of types. Run each check on data simulated with no
					types before reading a pass as support; a <a href="{resolve('methods/')}#reuse">short recipe</a> is on the Methods page.
					This concerns groups built from reported diagnoses, not subtypes built from traits or genetics.
				</p>
			</div>
		</div>

		<h3>What these 18 questions never asked</h3>
		<p class="prose">
			How autistic people describe themselves. Strengths. Sensory experience, language, or how much support a child needs. Whether
			a diagnosis was missed for want of a specialist. The models are fit without survey weights and describe the children
			surveyed; the simulations do not let answers change with age; and no outside expert has reviewed this.
		</p>

		<p class="prose">
			The sorting drew four tidy groups on all three sets of children at the top of this page, and the standard checks, at the
			usual pass mark, mostly could not tell them apart either. What did was comparing the real children with simulated ones,
			score by score.
		</p>
		<p class="prose handoff">
			Try it yourself: <a href={resolve('explore/')}>draw your own two cuts on the map</a> and see how close they come to the four
			groups.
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
	.why {
		padding-block: 0.5rem 1rem;
	}
	.found p {
		margin: 0;
	}
	.found p + p {
		margin-top: 0.5rem;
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
	.lede {
		font-size: var(--step-1);
		line-height: 1.55;
		max-width: 42rem;
	}
	.found {
		margin-top: 1.5rem;
		max-width: 46rem;
		padding: 1.25rem 1.5rem 1rem;
		background: #fff;
		border-left: 4px solid var(--ink);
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
	.terms {
		max-width: 42rem;
		padding-left: 1.1rem;
	}
	.terms li + li {
		margin-top: 0.6rem;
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
	.aside,
	.caption,
	.loading,
	.hint {
		font-size: var(--step--1);
		color: var(--ink-2);
	}
	.aside {
		max-width: 44rem;
	}
	.caption {
		margin-top: 0.75rem;
		max-width: 48rem;
	}
	.controls {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem;
		margin-block: 1.5rem 0.5rem;
		font-size: var(--step--1);
	}
	.controls button {
		font: inherit;
		color: var(--ink);
		background: #fff;
		border: 1px solid var(--rule);
		border-radius: 999px;
		padding: 0.25rem 0.8rem;
		cursor: pointer;
		transition: background-color 150ms, color 150ms, border-color 150ms;
	}
	.controls button[aria-pressed='true'] {
		background: var(--ink);
		border-color: var(--ink);
		color: #fff;
	}
	.hint {
		margin-bottom: 1rem;
	}
	.after-figure {
		margin-top: 1.5rem;
	}
	h3 {
		margin-top: 2.5rem;
	}
	.readers {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 1.25rem;
		margin-top: 1rem;
	}
	.readers > div {
		padding: 1rem 1.25rem;
		background: #fff;
		border-top: 3px solid var(--ink);
	}
	.readers h4 {
		margin: 0 0 0.5rem;
		font-size: var(--step-0);
	}
	.readers p {
		margin: 0;
	}
	@media (max-width: 52rem) {
		.readers {
			grid-template-columns: minmax(0, 1fr);
		}
	}
	.handoff {
		margin-top: 1.5rem;
		font-weight: 600;
	}
	@media (prefers-reduced-motion: reduce) {
		.controls button {
			transition: none;
		}
	}
</style>
