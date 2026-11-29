<script lang="ts">
	import { onMount } from 'svelte';
	import ChildMap from '#lib/components/ChildMap.svelte';
	import Checklist from '#lib/components/Checklist.svelte';
	import CloudGuess from '#lib/components/CloudGuess.svelte';
	import FitByK from '#lib/components/FitByK.svelte';
	import OutcomeCheck from '#lib/components/OutcomeCheck.svelte';
	import ReplicationStrip from '#lib/components/ReplicationStrip.svelte';
	import StoryGuide from '#lib/components/StoryGuide.svelte';
	import TwoPictures from '#lib/components/TwoPictures.svelte';
	import GroupRates from '#lib/components/GroupRates.svelte';
	import ProbabilityBar from '#lib/components/ProbabilityBar.svelte';
	import ProfileRow from '#lib/components/ProfileRow.svelte';
	import { loadData, type Children, type Clouds, type Profiles } from '#lib/data.ts';
	import { againstRange, checkRows, mixtureRows, position, shapeRow } from '#lib/evidence.ts';
	import { resolve } from '$app/paths';
	import { percent, WORLD } from '#lib/groups.ts';

	let { data } = $props();

	const TITLE = 'Four groups of autistic children pass the usual tests. So do made-up children with no groups.';
	const REPO = 'https://github.com/Naalu/nsch-autism-subtypes';
	const AGREE = 0.65;

	const steps = [
		{ id: 'pictures', label: 'Types or scales?' },
		{ id: 'groups', label: 'The four groups' },
		{ id: 'tests', label: 'The usual tests' },
		{ id: 'made-up', label: 'Made-up children' },
		{ id: 'difference', label: 'Telling them apart' },
		{ id: 'meaning', label: 'What it means' }
	];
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
	const noGroupsJaccard = $derived(data.evidence.stability.simulated?.find((s) => s.data === 'continuum' && s.k === 4)?.min_jaccard ?? NaN);
	const k4 = $derived(data.evidence.checks_by_k.find((row) => row.K === 4)!);
	/** Checks where the real children fall inside the no-groups range, and where they fall outside it. */
	const inside = $derived(rows.filter((r) => position(r.real, r.noGroups) === 'within'));
	const outside = $derived(rows.filter((r) => position(r.real, r.noGroups) !== 'within'));
	const belowFour = $derived(rows.filter((r) => position(r.real, r.fourGroups) === 'below'));
	const two = (v: number) => v.toFixed(2);
	const lower = (s: string) => s.charAt(0).toLowerCase() + s.slice(1);
	const sets = $derived(rows[0].noGroups.length);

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
			Studies keep sorting autistic children into <a href={LITMAN}>subtypes</a> by their other diagnoses, and subtypes are proposed
			as a way to guide research and, in time, care. But <a href={AGELINK}>few studies check</a> that their subtypes hold up. We sorted
			{n} children from a national survey into four groups, ran the field's own checklist on them, and then ran the same checks on
			made-up children who have no groups at all.
		</p>
		<div class="found">
			<h2 class="found-title">What we found</h2>
			<ul class="prose">
				<li>The four groups pass most of the checklist. So do the made-up children with no groups, so passing does not show that
					autistic children come in four types.</li>
				<li>The children are better described as spread along two scales, one of developmental and language diagnoses and one of
					mental-health and behavioral diagnoses. The four groups are roughly the four corners of that spread.</li>
				<li>The spread is lumpier than two smooth scales alone would give, so scales are not the whole story either.</li>
			</ul>
			<p class="how">
				Groups from latent class analysis, scales from a latent trait model, compared by agreement between sortings (adjusted Rand
				index) and penalized fit (BIC). <a href={resolve('methods/')}>Methods and glossary</a>, <a href="{REPO}/tree/main/paper">paper</a>,
				<a href={REPO}>code</a>.
			</p>
		</div>
	</section>

	<StoryGuide {steps} />

	<section class="wide step" id="pictures" aria-labelledby="pictures-h">
		<p class="role">Step 1 of 6. The two pictures the rest of this page compares.</p>
		<h2 id="pictures-h">Types or scales?</h2>
		<p class="prose">
			A sorting method always returns groups when you ask for them. Ask for four and you get four, whether or not the children come
			in four kinds. So finding groups settles nothing. The question is which of two pictures the children look like.
		</p>
		<TwoPictures />
		<p class="prose">
			On this page a <strong>group</strong> is what a sorting method produces, and a <strong>type</strong> is a kind of child that
			exists whether or not anyone sorts. Later, the real children are compared with made-up children drawn from each picture.
		</p>
		<h3>The data: 18 yes-or-no answers per child</h3>
		<p class="prose">
			The National Survey of Children's Health asks parents which of 18 conditions a doctor or other provider has diagnosed in their
			child. Nearly all autistic children in the survey ({percent(data.numbers.share_with_any_condition.value)}) have at least one. One
			child's answers look like this row, which {example.count} children happen to share:
		</p>
		<div class="example">
			<ProfileRow answers={example.answers} conditions={data.model.conditions} />
		</div>
		<p class="aside">
			For each condition the survey asks whether a provider has ever said the child has it and, for most, whether the child has it
			now; a diagnosis counts here when both answers are yes. Five lifelong conditions (cerebral palsy, blood disorders, Down
			syndrome, hearing problems and vision problems) have no "now" question, so the first answer counts. These are diagnoses a
			parent reports: a child with fewer of them may have been diagnosed less often, which depends on things like access to
			specialists as well as on the child.
		</p>
	</section>

	<section class="wide step" id="groups" aria-labelledby="groups-h">
		<p class="role">Step 2 of 6. What the sorting method produces when asked for four.</p>
		<h2 id="groups-h">The four groups</h2>
		<p class="prose">
			We sorted the children with <a href="{resolve('methods/')}#g-lca"><strong>latent class analysis</strong></a>, a standard method for yes-or-no answers. It supposes a set
			number of hidden groups, each with its own rate for every diagnosis, and works out those rates together with each child's
			probability of belonging to each group, adjusting both until they stop changing. We chose it because it is built for yes-or-no
			data, because it gives probabilities instead of forcing every child into one group, and because subtype studies commonly use
			it. It has to be told how many groups to find. We used four: the largest number at which every group still holds together
			when the children are resampled.
		</p>
		<p class="look">What to look for: each group is named for the diagnoses that are common in it.</p>
		<GroupRates model={data.model} />
		<p class="prose after-figure">
			"Fewer reported diagnoses" does not mean none, or mild: about four in ten children in that group have ADHD.
		</p>

		<h3>Where the children sit</h3>
		<p class="prose">
			Each dot below is one child, placed by two scores built from their answers. One score rises with developmental delay, learning
			disability, speech or language disorder and intellectual disability; the other with anxiety, depression, ADHD and behavior
			problems.
		</p>
		<p class="look">
			What to look for: each color fills one corner, and the colors run into each other where they meet. The map shows where the
			groups sit. It cannot show whether there are gaps between them; step 4 explains why.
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
				Further along a scale means more reported diagnoses of that kind. It is not a measure of severity or of the child. Each
				position is an estimate, so children with identical answers land near each other, not on one spot.
				{#if colorBy === 'group'}
					Faded dots are children whose best-fitting group has less than 80% probability. The percentages are each group's estimated
					share of US children aged 6 to 17 whose parent reports a current autism diagnosis.
				{/if}
			</p>
		{/if}

		<h3>Some answers do not fit a group</h3>
		<p class="prose">
			Take the row from step 1: ADHD and anxiety, shared by {example.count} children. The model cannot decide which group fits these
			answers. Its best fit is {first.name}, at {percent(first.p)}, with {second.name} close behind at {percent(second.p)}.
		</p>
		<div class="bar">
			<ProbabilityBar probabilities={example.class_probabilities} groups={data.model.classes} />
		</div>
		<p class="prose">
			That split is about the model's uncertainty over a set of answers. It says nothing about any one of those children. Across
			all {n} children, {percent(data.numbers.share_best_fit_below_80.value)} have answers that no group fits with 80% probability.
		</p>
	</section>

	<section class="wide step" id="tests" aria-labelledby="tests-h">
		<p class="role">Step 3 of 6. Whether the groups pass the field's own checklist.</p>
		<h2 id="tests-h">The usual tests</h2>
		<p class="prose">
			A <a href={AGELINK}>2021 review of 156 autism subtyping studies</a> drew up a checklist of ways to show that groups are more
			than an accident of one sample and one method. No study in the review ran every item. We set our pass marks before fitting
			any model. Two terms come up throughout:
		</p>
		<ul class="prose terms">
			<li>
				<a href="{resolve('methods/')}#g-agreement"><strong>Agreement</strong></a> compares two sortings of the same children. 0 means no better than chance and 1 means identical;
				by a common rule of thumb, {AGREE} and up is moderate and 0.8 and up is good. Our pass mark is {AGREE}.
			</li>
			<li>
				<a href="{resolve('methods/')}#g-resampling"><strong>Resampling</strong></a> means drawing a new sample of the same size from our children at random, so some children are
				drawn twice and some are left out, then sorting again. We did this 200 times. A group holds together if mostly the same
				children land in it each time; our pass mark is an overlap of 0.75.
			</li>
		</ul>
		<Checklist numbers={data.numbers} />
		<p class="look">What to look for: each bar is one check's agreement, and the dashed line is the pass mark.</p>
		<ReplicationStrip {rows} simulated={false} passLine={{ value: AGREE, label: `Pass mark, ${AGREE}` }} />
		<p class="prose">
			The groups pass most of the checklist and fail one item. By the usual standard, this is where a subtype study ends: four
			groups in a national sample that come back in later survey years and in a new survey.
		</p>
	</section>

	<section class="wide step" id="made-up" aria-labelledby="made-up-h">
		<p class="role">Step 4 of 6. Whether passing those tests means anything.</p>
		<h2 id="made-up-h">The same tests on made-up children</h2>
		<p class="prose">
			Passing means something only if children without types would fail. So we made up two kinds of children, each set the size of
			the survey: <svg class="key" viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="4.5" fill={WORLD.scales} /></svg><strong>sets made up from the two scales, with no groups</strong>, and
			<svg class="key" viewBox="0 0 14 14" aria-hidden="true"><rect x="3" y="3" width="8" height="8" fill={WORLD.types} /></svg><strong>sets made up from the four groups as if they were truly separate types</strong>. First, a
			look at one set of each beside the real children, drawn the way the map above is drawn.
		</p>
		{#if clouds}
			<CloudGuess {clouds}>
				{#snippet after()}
					<p class="prose after-guess">
						The drawing assumes the scores follow a bell curve, and that assumption pulls any data into one round cloud. That is why
						the map in step 2 cannot show gaps, and why the comparison below uses numbers.
					</p>
				{/snippet}
			</CloudGuess>
		{:else if !failure}
			<p class="loading">Loading the three sets of children.</p>
		{/if}

		<h3>Now the checks</h3>
		<p class="look">
			What to look for: if the real children came in types, the black bars would sit among the amber squares. If passing meant
			something, the blue circles would fall left of the dashed pass mark while the black bars stayed right of it.
		</p>
		<ReplicationStrip {rows} passLine={{ value: AGREE, label: `Pass mark, ${AGREE}` }} />
		<p class="prose">
			Neither is what the chart shows. The real children score below the made-up types on {belowFour.length === rows.length
				? 'every one of these checks'
				: `${belowFour.length} of ${rows.length} checks`}, and made-up children with no groups pass about as well as the real ones:
			the spread of their {sets} sets takes in the real score on {inside.length} of the {rows.length} checks{#if outside.length}{' '}(the exceptions point both ways: {outside.map((r) => `${lower(r.label)}, ${againstRange(r.real, r.noGroups)}`).join('; ')}){/if}.
			Resampling is the one check where the real children do better than data with no groups: their least stable group holds
			together at {two(k4['least stable class (Jaccard)'])}, against {two(noGroupsJaccard)}.
		</p>
		<p class="prose">
			So passing the checklist does not show that the children come in four types. Children with no groups at all pass most of it.
		</p>
	</section>

	<section class="wide step" id="difference" aria-labelledby="difference-h">
		<p class="role">Step 5 of 6. Three measurements on which the two pictures give different answers.</p>
		<h2 id="difference-h">What can tell them apart</h2>

		<h3>How lumpy is the spread?</h3>
		<p class="look">
			What to look for: separate types make a lumpy spread and smooth scales do not. The closer the black bar is to the amber
			squares, the more the real children look like types.
		</p>
		<ReplicationStrip
			rows={[shape]}
			domain={[0, 220]}
			ticks={[0, 50, 100, 150, 200]}
			format={(v) => Math.round(v).toString()}
			tickFormat={(v) => v.toString()}
			note="Lumpiness: how much better a free-form spread fits the children than a smooth bell curve does. 0 means no lumps."
		/>
		<p class="prose">
			In between. The real children are lumpier than two smooth scales would give, and about half as lumpy as four separate types.
		</p>

		<h3>Does adding groups to the scales help?</h3>
		<p class="look">
			What to look for: a model can have both scales and groups. If the children came in types, adding a group to the scales should
			improve the fit as much as it does for the amber squares.
		</p>
		<ReplicationStrip
			rows={[mixture.gain]}
			domain={[0.3, 400]}
			log
			ticks={[1, 10, 100]}
			format={(v) => (v < 10 ? v.toFixed(1) : Math.round(v).toString())}
			tickFormat={(v) => v.toString()}
			legend={false}
			note="Improvement in fit from adding one group to the two scales. Each gridline is ten times the one before."
		/>
		<p class="prose">
			A little: more than it would for pure scales, and roughly fifteen times less than for separate types. The one extra group it
			finds holds {percent(mixtureShares[1])} of the children, who sit lower on the mental-health scale. It is a soft division: the
			model can place only {percent(mixture.placed.real)} of children on one side or the other with confidence, against
			{percent(Math.min(...mixture.placed.fourGroups))} or more for made-up types, and on children held back from the fit the
			improvement mostly disappears.
		</p>

		<h3>Does any number of groups fit as well as scales?</h3>
		<p class="look">
			What to look for: if the children came in four types, the line would bottom out at four. If groups described the children as
			well as scales do, it would reach the dashed lines.
		</p>
		<FitByK evidence={data.evidence} part="fit" />
		<p class="prose after-figure">
			It does neither. The fit keeps improving as groups are added, by less each time, and with eight groups it is still worse than
			two scales. A third, smaller scale of medical and sensory conditions fits better again. And past four groups, the groups stop
			holding together when the children are resampled.
		</p>
	</section>

	<section class="wide step" id="meaning" aria-labelledby="meaning-h">
		<p class="role">Step 6 of 6. The answer, what the groups are still good for, and what this cannot say.</p>
		<h2 id="meaning-h">What it means</h2>
		<p class="prose">
			Among US autistic children aged 6 to 17, the diagnoses parents report are spread mostly along two scales, one developmental
			and language, one mental health and behavior. The spread is lumpier than two smooth scales alone, with at most one soft
			division on top. It is not four types. The four groups are a summary of where children sit on the scales.
		</p>

		<h3>What the groups are still good for</h3>
		<p class="prose">
			As a summary they are useful. The groups differ in ways the sorting never saw: parents rate autism as severe for about one in
			five children in two of the groups and a few percent in the other two, and going without needed care and emergency visits both
			rise with the mental-health scale. But a child's two scale scores predict these outcomes as well as the group does, and the
			group label alone does no better than counting a child's diagnoses.
		</p>
		<OutcomeCheck outcomes={data.outcomes} model={data.model} part="rates" />

		<h3>What to take from this</h3>
		<div class="readers">
			<div>
				<h4>If you are a parent or an autistic person</h4>
				<p>
					A group here is a summary of a set of answers. It is not a kind of child, and nothing on this site can tell you which group
					a child is in. This is also not the "four types of autism" in the news in 2025: that study used different data and asked a
					different question. The rates above are averages over thousands of children and predict nothing for any one child.
				</p>
			</div>
			<div>
				<h4>If you work with autistic children</h4>
				<p>
					A child's own list of diagnoses says more than a group label built from it: in these data the label added almost nothing
					once the diagnoses were known. Fewer reported diagnoses can mean less access to diagnosis as well as fewer needs.
				</p>
			</div>
			<div>
				<h4>If you do or read this kind of research</h4>
				<p>
					Groups that replicate are not evidence of types: a sorting method will cut a smooth spread into stable pieces. Before
					believing a set of subtypes, run the same checks on data made up with no groups in it.
				</p>
			</div>
		</div>

		<h3>What this cannot say</h3>
		<p class="prose">
			These are diagnoses a parent reports in one survey, which depend on access to specialists as well as on the child. They say
			nothing about autistic traits themselves, about severity, or about any child's needs. The made-up comparisons rest on {sets}
			sets of each kind, and neither made-up picture matches the real children exactly. Studies that find subtypes in other data,
			such as genetics or detailed trait measures, are asking a different question of different evidence.
		</p>
		<p class="prose handoff">
			Try it yourself: <a href={resolve('explore/')}>draw your own two cuts on the map</a> and see how close they come to the four
			groups.
		</p>
	</section>
</article>

<style>
	.opening {
		padding-block: clamp(2rem, 5vw, 3.5rem) 1.5rem;
	}
	.opening h1 {
		max-width: 56rem;
	}
	.lede {
		font-size: var(--step-1);
		line-height: 1.55;
		max-width: 42rem;
	}
	.key {
		width: 0.8em;
		height: 0.8em;
		margin-right: 0.25em;
	}
	.found {
		margin-top: 2rem;
		max-width: 46rem;
		padding: 1.25rem 1.5rem 1rem;
		background: #fff;
		border-left: 4px solid var(--ink);
	}
	.found-title {
		font-size: var(--step-0);
		margin: 0 0 0.5rem;
	}
	.found ul {
		margin: 0;
		padding-left: 1.1rem;
	}
	.found li + li {
		margin-top: 0.5rem;
	}
	.how {
		margin: 1rem 0 0;
		font-size: var(--step--1);
		color: var(--ink-2);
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
	.after-guess,
	.after-figure {
		margin-top: 1.5rem;
	}
	h3 {
		margin-top: 2.5rem;
	}
	.readers {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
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
		font-size: var(--step--1);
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
