<script lang="ts">
	import { onMount } from 'svelte';
	import ChildMap from '#lib/components/ChildMap.svelte';
	import CloudGuess from '#lib/components/CloudGuess.svelte';
	import FitByK from '#lib/components/FitByK.svelte';
	import OutcomeCheck from '#lib/components/OutcomeCheck.svelte';
	import ReplicationStrip from '#lib/components/ReplicationStrip.svelte';
	import YearMaps from '#lib/components/YearMaps.svelte';
	import GroupRates from '#lib/components/GroupRates.svelte';
	import ProbabilityBar from '#lib/components/ProbabilityBar.svelte';
	import ProfileRow from '#lib/components/ProfileRow.svelte';
	import { loadData, type Children, type Clouds, type Profiles } from '#lib/data.ts';
	import { againstRange, checkRows, mixtureRows, position, shapeRow } from '#lib/evidence.ts';
	import { resolve } from '$app/paths';
	import { percent } from '#lib/groups.ts';

	let { data } = $props();

	const TITLE = "Do autistic children's other diagnoses sort them into types?";
	const AGELINK = 'https://doi.org/10.1016/j.cpr.2021.102033';
	const LITMAN = 'https://doi.org/10.1038/s41588-025-02224-z';

	const n = $derived(data.numbers.children.value.toLocaleString('en-US'));
	const example = $derived(data.context.example);
	const [first, second] = $derived(
		example.class_probabilities
			.map((p, group) => ({ p, group, name: data.model.classes[group].short_name }))
			.sort((a, b) => b.p - a.p)
	);

	const rows = $derived(checkRows(data.evidence.replication));
	const shape = $derived(shapeRow(data.evidence.shape));
	const mixture = $derived(mixtureRows(data.evidence.mixture));
	const mixtureShares = $derived(
		JSON.parse(data.evidence.mixture.real.find((r) => r.version === 'shared spread' && r.groups === 2)?.group_shares ?? '[1, 0]') as number[]
	);
	const mixtureHeldout = (split: string) => {
		const h = data.evidence.mixture.heldout.find((r) => r.split === split && r.version === 'shared spread' && r.groups === 2);
		return h ? `${h.gain_over_one_group.toFixed(1)} (standard error ${h.gain_se.toFixed(1)})` : '';
	};
	const noGroupsJaccard = $derived(data.evidence.stability.simulated?.find((s) => s.data === 'continuum' && s.k === 4)?.min_jaccard ?? NaN);
	const k4 = $derived(data.evidence.checks_by_k.find((row) => row.K === 4)!);
	/** Checks where the real children fall inside the no-groups range, and where they fall outside it. */
	const inside = $derived(rows.filter((r) => position(r.real, r.noGroups) === 'within'));
	const outside = $derived(rows.filter((r) => position(r.real, r.noGroups) !== 'within'));
	const belowFour = $derived(rows.filter((r) => position(r.real, r.fourGroups) === 'below'));
	const two = (v: number) => v.toFixed(2);
	const lower = (s: string) => s.charAt(0).toLowerCase() + s.slice(1);

	let map = $state<{ children: Children; profiles: Profiles } | null>(null);
	let clouds = $state<Clouds | null>(null);
	let failure = $state<string | null>(null);
	let colorBy = $state('group');

	const views = [
		{ value: 'group', label: 'Group' },
		{ value: 'adhd', label: 'ADHD' },
		{ value: 'speech', label: 'Speech or language disorder' }
	];

	onMount(async () => {
		try {
			const [children, profiles, cloudData] = await Promise.all([
				loadData<Children>('children.json'),
				loadData<Profiles>('profiles.json'),
				loadData<Clouds>('clouds.json')
			]);
			map = { children, profiles };
			clouds = cloudData;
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
		<h1>{TITLE}</h1>
		<p class="lede prose">
			Nearly all autistic children ({percent(data.numbers.share_with_any_condition.value)} in this survey) have other diagnoses too.
			Studies that sort them by those diagnoses usually report <a href={LITMAN}>three or four subtypes</a>, and
			<a href={AGELINK}>few check</a> that the subtypes hold up. We found four groups among {n} children, and they held up in later survey
			years, in the 2025 survey and under resampling. Then we asked whether that proves they are real.
		</p>
	</section>

	<section class="wide step first" aria-labelledby="one-row">
		<h2 id="one-row">One row of answers</h2>
		<p class="prose">
			The National Survey of Children's Health asks parents which of 18 conditions a doctor or other provider has diagnosed in their
			child. This exact row of answers is shared by {example.count} children:
		</p>
		<div class="example">
			<ProfileRow answers={example.answers} conditions={data.model.conditions} />
		</div>
		<p class="prose">
			A model that sorts children into four groups cannot decide which group fits these answers. Its best fit is
			{first.name}, at {percent(first.p)}, with {second.name} close behind at {percent(second.p)}.
		</p>
		<div class="bar">
			<ProbabilityBar probabilities={example.class_probabilities} groups={data.model.classes} />
		</div>
		<p class="aside">
			For each condition the survey asks whether a provider has ever said the child has it and, for most, whether the child has it
			now; a diagnosis counts here when both answers are yes. Five lifelong conditions (cerebral palsy, blood disorders, Down
			syndrome, hearing problems and vision problems) have no "now" question, so the first answer counts. These are diagnoses a
			parent reports: a child with fewer of them may have been diagnosed less often, which depends on things like access to
			specialists as well as on the child.
		</p>
	</section>

	<section class="wide step" aria-labelledby="four-groups">
		<h2 id="four-groups">Four groups</h2>
		<p class="prose">
			Asked for four groups, a model splits the {n} children into four. Each dot below is one child, placed by two scores built from
			their answers. One score rises with developmental delay, learning disability, speech or language disorder and intellectual
			disability; the other with anxiety, depression, ADHD and behavior problems.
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
			<p class="hint">Color by ADHD and the dark dots climb; color by speech or language disorder and they run to the right.</p>
			<ChildMap children={map.children} profiles={map.profiles} model={data.model} {colorBy} label="Map of {n} autistic children" />
			<p class="caption">
				Each child's position is an estimate drawn from their answers, so children with identical answers land near each other, not
				on one spot.
				{#if colorBy === 'group'}
					Faded dots are children whose best-fitting group has less than 80% probability. The percentages are each group's
					estimated share of US children aged 6 to 17 whose parent reports a current autism diagnosis.
				{/if}
				This view assumes positions follow a bell curve, which pulls any data into one round cloud, so the absence of gaps here is not
				evidence either way. We come back to that below.
			</p>
		{/if}

		<div class="rates">
			<p class="prose">
				The names describe the diagnoses that are common in each group. Each column is one group; the bars show how many of its
				children have each diagnosis.
			</p>
			<GroupRates model={data.model} />
		</div>
	</section>

	<section class="wide step" aria-labelledby="hold-up">
		<h2 id="hold-up">They hold up</h2>
		<p class="prose">
			A grouping that turns up in one sample and nowhere else is noise, so we checked whether these four come back. Each check below
			sorts the children a second time, a different way, and measures how well the two sortings agree: 0 is no better than chance,
			1 is identical.
		</p>
		<ReplicationStrip {rows} simulated={false} ticks={[0.4, 0.6, 0.8, 1.0]} legend={false} />
		<p class="prose">
			Sorted on 2016 to 2021 and on 2022 to 2024 separately, the later children were sorted much the same way both times (agreement
			{two(k4['held-out years'])}). Applied to the 2025 survey, which we held back until the end, the four groups agreed at
			{two(k4['2025 forward test'])}. And when we resampled the children over and over, even the least stable group kept an overlap
			of {two(k4['least stable class (Jaccard)'])} with itself (1 would mean the same children every time).
		</p>
		<YearMaps years={data.years} model={data.model} />
		<p class="caption">
			The map: each square is a patch of the map for one survey year, colored by the most common group there; stronger squares hold
			more children, and patches with fewer than {data.years.min_cell} children are left out. The groups were fitted once on all years
			together, so the colored areas cannot move from year to year; the map shows that every year's children fill all four, and the
			agreement numbers above are the test of whether the groups come back. The chart: each group's estimated share of US children
			aged 6 to 17 whose parent reports a current autism diagnosis, with 95% intervals.
		</p>
		<p class="prose">
			By the usual standard, this is where a subtype study ends: four groups in a national sample that come back in later survey
			years and in a new survey.
		</p>
	</section>

	<section class="wide step" aria-labelledby="three-clouds">
		<h2 id="three-clouds">This picture can't show groups</h2>
		<p class="prose">
			Here is a harder test. Below are three sets of 2,500 children, drawn the way the map above draws them. One is a sample of the
			real survey. One is made up from the four groups the model found, as if they were truly separate types. One is made up with no
			groups at all: every made-up child sits somewhere on the same two smooth scales.
		</p>
		{#if clouds}
			<CloudGuess {clouds}>
				{#snippet after()}
					<p class="prose after-guess">
						The usual drawing assumes the scores follow a bell curve, and that assumption pulls any data into one round cloud, which
						is why the map above cannot show gaps either. A direct measurement can: how much better a lumpy distribution fits the
						children than a bell curve does. Here it is for the real children and for five survey-sized made-up sets of each kind.
					</p>
					<ReplicationStrip
						rows={[shape]}
						domain={[0, 220]}
						ticks={[0, 50, 100, 150, 200]}
						format={(v) => Math.round(v).toString()}
						tickFormat={(v) => v.toString()}
						note="Improvement in log-likelihood over a bell curve; higher means lumpier."
					/>
					<p class="prose">
						The real children sit about halfway: lumpier than a smooth continuum, about half as lumpy as four separate groups. The
						last checks below ask what that lumpiness is.
					</p>
				{/snippet}
			</CloudGuess>
		{:else if !failure}
			<p class="loading">Loading the three sets of children.</p>
		{/if}
	</section>

	<section class="wide step" aria-labelledby="turn">
		<h2 id="turn">Made-up children with no groups pass too</h2>
		<p class="prose">
			Now the same checks, run on made-up children: five sets made up from the two scales with no groups, and five made up from the
			four groups as if they were truly separate types. Each set is the same size as the survey. If children really fell into these
			four groups, the real children should score like the second kind.
		</p>
		<ReplicationStrip {rows} ticks={[0.4, 0.6, 0.8, 1.0]} />
		<p class="prose">
			They do not. The real children score below the made-up four groups on {belowFour.length === rows.length
				? 'every one of these checks'
				: `${belowFour.length} of ${rows.length} checks`}. Made-up children with no groups pass about as well as the real ones: their
			range takes in the real score on {inside.length} of the {rows.length} checks{#if outside.length},
				and the exceptions point both ways ({outside.map((r) => `${lower(r.label)}: ${againstRange(r.real, r.noGroups)}`).join('; ')}){/if}.
			Resampling is the one check where the real children clearly beat data with no groups: their least stable group holds together
			at {two(k4['least stable class (Jaccard)'])}, against {two(noGroupsJaccard)} for the made-up set.
		</p>
		<p class="prose">
			So passing these checks does not show that the children come in four types. Children with no groups at all pass most of them
			too, and the real children never reach the scores that four separate groups produce.
		</p>
	</section>

	<section class="wide step" aria-labelledby="more-checks">
		<h2 id="more-checks">Three checks that can tell the difference</h2>
		<p class="prose">
			The checks above could not tell groups from scales. These three can, and they point the same way.
		</p>

		<h3>A second group on top of the scales barely helps</h3>
		<p class="prose">
			A model can have both: two scales, with separate groups sitting on top of them. If the children came in types, adding groups
			on top of the scales should improve the fit a lot, as it does for the made-up four groups. For the real children it barely
			does, and the split it finds is soft.
		</p>
		<ReplicationStrip
			rows={[mixture.gain]}
			domain={[0.3, 400]}
			log
			ticks={[1, 10, 100]}
			format={(v) => (v < 10 ? v.toFixed(1) : Math.round(v).toString())}
			tickFormat={(v) => v.toString()}
			note="Improvement in log-likelihood from adding a second group, on a log scale; higher means a clearer second group."
		/>
		<ReplicationStrip
			rows={[mixture.placed]}
			domain={[0, 1]}
			ticks={[0, 0.25, 0.5, 0.75, 1]}
			format={(v) => percent(v)}
			tickFormat={(v) => percent(v)}
			legend={false}
			note="Share of children the two-group model places in one group with 80% probability or more."
		/>
		<p class="prose">
			The second group holds {percent(mixtureShares[1])} of the children and sits lower on the mental-health scale, but only
			{percent(mixture.placed.real)} of children can be placed in either group with confidence, against
			{percent(Math.min(...mixture.placed.fourGroups))} or more when the four groups are built in. On children held back from the
			fit, the gain shrinks to {mixtureHeldout('2022_24')} on 2022 to 2024 and {mixtureHeldout('2025')} on 2025. Even in the four-group
			model, {percent(data.numbers.share_best_fit_below_80.value)} of children get no group with 80% probability.
		</p>

		<h3>No number of groups fits as well as two scales</h3>
		<p class="prose">
			If children came in four types, four groups should fit clearly better than three or five. Instead the fit keeps improving as
			groups are added, by less each time, up to eight, and every number of groups fits worse than placing the children on two
			continuous scales. Past four, the groups also stop holding together.
		</p>
		<FitByK evidence={data.evidence} />

		<h3>The groups add little to the scales</h3>
		<p class="prose">
			The groups do differ in outcomes. Parents rate autism as severe for about one in five children in the developmental and
			language group and in both, against a few percent in the other two; going without needed care and emergency visits rise with
			the mental-health scale. But predicting outcomes in the 2025 survey, which none of these models saw, the group label adds
			little once the two scale scores are known, and alone it does no better than counting a child's diagnoses.
		</p>
		<OutcomeCheck outcomes={data.outcomes} model={data.model} />
	</section>

	<section class="wide step" aria-labelledby="what-it-says">
		<h2 id="what-it-says">What this says, and what it can't</h2>
		<div class="claims">
			<div>
				<h3>What it says</h3>
				<p class="prose">
					Among US autistic children aged 6 to 17, the diagnoses parents report vary along two continuous scales, one developmental
					and language, one mental health and behavior, with at most one soft split on top. The four groups are a useful summary of
					where children sit on those scales: they replicate, and they line up with real differences in outcomes. They are not
					evidence that autistic children come in four types.
				</p>
			</div>
			<div>
				<h3>What it can't say</h3>
				<p class="prose">
					Nothing here describes or classifies an individual child. These are diagnoses a parent reports, which depend on access to
					specialists as well as on the child, and they say nothing about autistic traits themselves or about any child's needs. Studies
					that find subtypes in other data, such as genetics or detailed behavioral measures, are asking a different question of
					different evidence.
				</p>
			</div>
		</div>
		<p class="prose handoff">
			Try it yourself: <a href="{resolve('explore/')}">draw your own two cuts on the map</a> and see how close they come to the four
			groups.
		</p>
	</section>
</article>

<style>
	.opening {
		padding-block: clamp(2rem, 5vw, 3.5rem) 0;
	}
	.opening h1 {
		max-width: 56rem;
	}
	.lede {
		font-size: var(--step-1);
		line-height: 1.55;
		max-width: 40rem;
	}
	.step {
		padding-block: 3rem 1rem;
	}
	.step.first {
		padding-top: 1.5rem;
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
	.caption {
		margin-top: 0.75rem;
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
	}
	.controls button[aria-pressed='true'] {
		background: var(--ink);
		border-color: var(--ink);
		color: #fff;
	}
	.hint {
		margin-bottom: 1rem;
	}
	.rates {
		margin-top: 3rem;
	}
	.after-guess {
		margin-top: 1.5rem;
	}
	h3 {
		margin-top: 2.5rem;
	}
	.claims {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 1rem 3rem;
		max-width: 60rem;
	}
	@media (max-width: 46rem) {
		.claims {
			grid-template-columns: minmax(0, 1fr);
		}
	}
	.claims h3 {
		margin-top: 0.5rem;
	}
	.handoff {
		margin-top: 1.5rem;
		font-weight: 600;
	}
</style>
