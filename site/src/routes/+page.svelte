<script lang="ts">
	import { onMount } from 'svelte';
	import ChildMap from '#lib/components/ChildMap.svelte';
	import Checklist from '#lib/components/Checklist.svelte';
	import CloudGuess from '#lib/components/CloudGuess.svelte';
	import OutcomeCheck from '#lib/components/OutcomeCheck.svelte';
	import ReplicationStrip from '#lib/components/ReplicationStrip.svelte';
	import StoryGuide from '#lib/components/StoryGuide.svelte';
	import TwoPictures from '#lib/components/TwoPictures.svelte';
	import GroupRates from '#lib/components/GroupRates.svelte';
	import ProbabilityBar from '#lib/components/ProbabilityBar.svelte';
	import ProfileRow from '#lib/components/ProfileRow.svelte';
	import { loadData, type Children, type Clouds, type Profiles } from '#lib/data.ts';
	import { checkRows, improvementOverCount, mixtureRows, position, shapeRow } from '#lib/evidence.ts';
	import { resolve } from '$app/paths';
	import { percent, WORLD } from '#lib/groups.ts';

	let { data } = $props();

	const TITLE = "Autistic children keep getting sorted into types by their other diagnoses. The tests meant to show the types are real can't tell.";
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
	const belowFour = $derived(rows.filter((r) => position(r.real, r.fourGroups) === 'below'));
	const two = (v: number) => v.toFixed(2);
	const sets = $derived(rows[0].noGroups.length);
	const range = (xs: number[], f: (v: number) => string = two) => `${f(Math.min(...xs))} to ${f(Math.max(...xs))}`;
	const median = (xs: number[]) => [...xs].sort((a, b) => a - b)[Math.floor(xs.length / 2)];

	/** The second-method check is read apart: sets made up from real types fail it too. */
	const KMEANS = 'second method (k-means)';
	const kmeans = $derived(rows.find((r) => r.key === KMEANS)!);
	const others = $derived(rows.filter((r) => r.key !== KMEANS));
	const typesFailKmeans = $derived(kmeans.fourGroups.every((v) => v < AGREE));
	/** How often a set with no groups clears the pass mark, over the checks that types can pass. */
	const noGroupsPass = $derived(
		others.flatMap((r) => r.noGroups).filter((v) => v >= AGREE).length / others.flatMap((r) => r.noGroups).length
	);
	const lumps = $derived({
		none: Math.round(shape.real / median(shape.noGroups)),
		types: shape.real / median(shape.fourGroups)
	});
	const heldout = $derived(
		data.evidence.mixture.heldout.filter((h) => h.version === 'shared spread' && h.groups === 2).map((h) => h.gain_over_one_group)
	);
	const gains = $derived(
		Object.fromEntries(
			['severity', 'forgone_care', 'er_visits'].map((o) => {
				const rows = improvementOverCount(data.outcomes.heldout_2025, o);
				const of = (m: string) => rows.find((r) => r.model === m)!.percent;
				return [o, { label: of('class'), scores: of('factor scores'), all: of('all 18 flags') }];
			})
		)
	);
	const signed = (v: number) => `${v < 0 ? '−' : ''}${Math.abs(v).toFixed(1)}%`;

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
		<p class="byline">
			By Chris Reger and Haley Berger, for a graduate course in unsupervised learning at Northern Arizona University.
			<a href={resolve('methods/')}>Methods and glossary</a>, <a href="{REPO}/tree/main/paper">paper</a>, <a href={REPO}>code</a>.
		</p>
		<p class="lede prose">
			In 2025 a widely covered study described <a href={LITMAN}>four subtypes of autism</a>. Subtypes are proposed as a way to
			guide research and, in time, care: which children are studied together, and eventually what support a child is offered. If
			the types are not real kinds of children, both can go wrong. Yet a <a href={AGELINK}>2021 review</a> found that few
			subtyping studies check whether their subtypes hold up.
		</p>
		<p class="lede prose">
			We did not test the 2025 study. We tried the same kind of sorting on different data, the other diagnoses that parents of
			{n} autistic children reported in a national survey, and then tested the tests. We ran the field's checklist on our four
			groups, and ran it again on computer-generated survey answers built to contain no groups at all.
		</p>
		<div class="found">
			<h2 class="found-title">What we found</h2>
			<ul class="prose">
				<li>Our four groups pass most of the checklist. Computer-generated children with no groups clear the same pass mark
					{percent(noGroupsPass)} of the time, so passing does not show that autistic children come in four types.</li>
				<li>The children are better described as spread along two scales, one of developmental and language diagnoses and one of
					mental-health and behavioral diagnoses. The four groups are roughly the four corners of that spread, and
					{percent(data.numbers.share_best_fit_below_80.value)} of children have answers that no group fits with confidence.</li>
				<li>The spread is lumpier than two smooth scales alone would give, so scales are not the whole story either.</li>
			</ul>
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
			These are idealized sketches; real data is never this tidy. On this page a <strong>group</strong> is what a sorting method
			produces, and a <strong>type</strong> is a kind of child that exists whether or not anyone sorts. Later, the real children
			are compared with computer-generated children drawn from each picture.
		</p>
		<h3>The data: 18 yes-or-no answers per child</h3>
		<p class="prose">
			The National Survey of Children's Health asks parents which of 18 conditions a doctor or other provider has diagnosed in their
			child. Nearly all autistic children in the survey ({percent(data.numbers.share_with_any_condition.value)}) have at least one
			reported. One child's answers look like this row, which {example.count} children happen to share:
		</p>
		<div class="example">
			<ProfileRow answers={example.answers} conditions={data.model.conditions} />
		</div>
		<p class="aside">
			The condition names are the survey's own wording, shortened; "behavior problems" is the survey's "behavioral or conduct
			problems". For each condition the survey asks whether a provider has ever said the child has it and, for most, whether the
			child has it now; a diagnosis counts here when both answers are yes. Five conditions (cerebral palsy, blood disorders, Down
			syndrome, hearing problems and vision problems) have no "now" question, so the first answer counts. Every answer is a
			parent's report. A child with fewer reported diagnoses may have been diagnosed less often, which depends on things like
			access to specialists as well as on the child. No autistic person answered for themselves.
		</p>
	</section>

	<section class="wide step" id="groups" aria-labelledby="groups-h">
		<p class="role">Step 2 of 6. What the sorting method produces when asked for four.</p>
		<h2 id="groups-h">The four groups</h2>
		<p class="prose">
			We sorted the children with <a href="{resolve('methods/')}#g-lca"><strong>latent class analysis</strong></a>, a standard method
			for yes-or-no answers. It looks for a set number of groups such that, within each group, children share roughly the same
			chance of each diagnosis, and it gives every child a probability of belonging to each group instead of forcing a choice.
			Subtype studies commonly use it. It has to be told how many groups to find. We used four, the largest number at which every
			group stayed intact under the stability test described in step 3.
		</p>
		<p class="look">What to look for: each group is named for the diagnoses that are common in it.</p>
		<GroupRates model={data.model} />
		<p class="prose after-figure">
			"Fewer reported diagnoses" does not mean none, or mild: about four in ten children in that group have a reported ADHD
			diagnosis.
		</p>

		<h3>Where the children sit</h3>
		<p class="prose">
			Each dot below is one child, placed by two scores built from their answers by a second model that has scales and no groups
			(<a href="{resolve('methods/')}#g-trait">how</a>). One score rises with reported developmental delay, learning disability,
			speech or language disorder and intellectual disability. The other rises with reported anxiety, depression, ADHD and behavior
			problems; the model, not us, put ADHD there.
		</p>
		<p class="look">
			What to look for: each color fills one corner, and the colors run into each other where they meet. Use the map to see where
			the groups sit and how they blend. Do not use it to judge whether there are gaps between them: the method that places the
			dots spreads any data into one cloud, as step 4 shows.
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
					Try ADHD: the children with that diagnosis sit toward the top. Try speech or language disorder: they sit toward the right.
				{:else}
					Dark dots are children with this diagnosis reported; pale dots are children without it.
				{/if}
			</p>
			<ChildMap children={map.children} profiles={map.profiles} model={data.model} {colorBy} label="Map of {n} autistic children" />
			<p class="caption">
				Further along a scale means more reported diagnoses of that kind. It is not a measure of severity, of ability or of the
				child, and it is not a normed score. Each dot is one plausible position for a child's answers, so children with identical
				answers land near each other, not on one spot.
				{#if colorBy === 'group'}
					Faded dots are children whose best-fitting group has less than 80% probability. The percentages are each group's estimated
					share of US children aged 6 to 17 whose parent reports a current autism diagnosis, using the survey's weights and pooling
					2016 to 2024.
				{/if}
			</p>
		{/if}

		<h3>Some answers fall between two groups</h3>
		<p class="prose">
			Take the row from step 1: ADHD and anxiety, shared by {example.count} children. The model cannot decide which group these
			answers belong to. Its best guess is {first.name}, at {percent(first.p)}, with {second.name} close behind at
			{percent(second.p)}.
		</p>
		<div class="bar">
			<ProbabilityBar probabilities={example.class_probabilities} groups={data.model.classes} />
		</div>
		<p class="prose">
			The split describes the model's uncertainty about a set of answers. It does not describe any one of those children. Across
			all {n} children, {percent(data.numbers.share_best_fit_below_80.value)} have answers that the model cannot place in any group
			with 80% probability.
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
				<a href="{resolve('methods/')}#g-agreement"><strong>Agreement</strong></a> compares two sortings of the same children. Each
				check fits a second model on other children (later survey years, say), has both models sort those children, and scores how
				alike the two sortings are. 0 means no better than chance and 1 means identical; by a common rule of thumb, {AGREE} and up
				is moderate and 0.8 and up is good. Our pass mark is {AGREE}.
			</li>
			<li>
				<a href="{resolve('methods/')}#g-resampling"><strong>Resampling</strong></a> is the stability test. Draw a new sample of the
				same size from our children at random, so some are drawn twice and some are left out, and sort again. We did this 200
				times. A group stays intact if mostly the same children land in it each time; our pass mark is an overlap of 0.75.
			</li>
		</ul>
		<p class="look">
			What to look for: the verdict column. The last column shows how few studies run each check at all.
		</p>
		<Checklist numbers={data.numbers} />
		<p class="prose">
			The groups pass most of the checklist and fail one item. By the usual standard, this is where a subtype study ends: four
			groups in a national sample that come back in later survey years and in a new survey.
		</p>
	</section>

	<section class="wide step" id="made-up" aria-labelledby="made-up-h">
		<p class="role">Step 4 of 6. Whether passing those tests means anything.</p>
		<h2 id="made-up-h">The same tests on made-up children</h2>
		<p class="prose">
			Passing means something only if children without types would fail. To find out, we had a computer generate survey answers
			for children who do not exist. Every real child was given a new set of 18 answers drawn at random from a model, keeping the
			child's real survey year and age so each check splits the made-up children exactly as it splits the real ones. We did this
			{sets} times from each of two models:
		</p>
		<ul class="prose terms">
			<li>
				<svg class="key" viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="4.5" fill={WORLD.scales} /></svg><strong
					>No groups.</strong
				> Answers drawn from the two scales fitted to the real children. There are no groups anywhere in these sets.
			</li>
			<li>
				<svg class="key" viewBox="0 0 14 14" aria-hidden="true"><rect x="3" y="3" width="8" height="8" fill={WORLD.types} /></svg
				><strong>Real types.</strong> Answers drawn from our four fitted groups, treating them as four real types. These types are
				only as distinct as our groups are, which is less tidy than the sketch in step 1.
			</li>
		</ul>
		<p class="prose">First, a look at one set of each beside the real children, drawn the way the map in step 2 is drawn.</p>
		{#if clouds}
			<CloudGuess {clouds}>
				{#snippet after()}
					<p class="prose after-guess">
						All three look alike because of how the dots are placed: the scales model assumes scores follow a bell curve, and that
						pulls any data toward one round cloud. A picture like this cannot show gaps, so the comparison below uses numbers.
					</p>
				{/snippet}
			</CloudGuess>
		{:else if !failure}
			<p class="loading">Loading the three sets of children.</p>
		{/if}

		<h3>Now the checks</h3>
		<p class="look">
			What to look for: the blue circles are children with no groups. Most sit right of the dashed pass mark, in the same stretch
			as the black bars for the real children. The shaded bands show the full range of each kind.
		</p>
		<ReplicationStrip
			{rows}
			passLine={{ value: AGREE, label: `Pass mark, ${AGREE}` }}
			notes={typesFailKmeans ? { [KMEANS]: 'Even made-up real types fail this one.' } : {}}
			note="Agreement between two sortings of the same children: 0 is no better than chance, 1 is identical. The axis starts at 0.4."
		/>
		<p class="prose">
			Children with no groups pass too. On the four checks above the k-means row, sets with no groups clear the pass mark
			{percent(noGroupsPass)} of the time, and on {inside.length === rows.length ? `all ${rows.length}` : `${inside.length} of the ${rows.length}`}
			checks the real children's score falls inside the range those sets produce. Made-up real types usually score higher than
			the real children do: on {belowFour.length} of the {rows.length} checks the real score is below every one of them.
		</p>
		{#if typesFailKmeans}
			<p class="prose">
				The check our groups failed in step 3 turns out to say nothing either way. Made-up real types fail it as well, scoring
				{range(kmeans.fourGroups)} against a pass mark of {AGREE}.
			</p>
		{/if}
		<p class="prose">
			Resampling is the one check where the real children did better than children with no groups: their least stable group stays
			intact at {two(k4['least stable class (Jaccard)'])}, against {two(noGroupsJaccard)} for the one no-groups set we resampled.
			Both clear the pass mark of 0.75.
		</p>
		<p class="prose">
			So passing the checklist does not show that the children come in four types. Children with no groups at all pass most of it.
		</p>
	</section>

	<section class="wide step" id="difference" aria-labelledby="difference-h">
		<p class="role">Step 5 of 6. A measurement on which the two pictures give different answers.</p>
		<h2 id="difference-h">What can tell them apart</h2>
		<p class="prose">
			The checklist cannot separate the two pictures, so we looked for a measurement that can. Separate types make a lumpy
			spread: clumps with thinner stretches between them. Smooth scales make one even cloud. Lumpiness can be measured without
			drawing anything.
		</p>
		<p class="look">
			What to look for: the blue circles show how lumpy children with no groups look, and the amber squares how lumpy real types
			look. The two do not overlap, so this measurement can tell them apart. The black bar is the real children.
		</p>
		<ReplicationStrip
			rows={[{ ...shape, label: 'Lumpiness of the spread' }]}
			domain={[0, 250]}
			ticks={[0, 50, 100, 150, 200]}
			format={(v) => Math.round(v).toString()}
			tickFormat={(v) => v.toString()}
			note="How much better a free-form spread fits the children than a smooth bell curve does. 0 is a perfect bell curve; the units are those of the models' fit and matter only relative to the made-up sets."
		/>
		<p class="prose">
			In between. The real children are about {lumps.none} times as lumpy as children with no groups, and about
			{lumps.types > 0.4 && lumps.types < 0.6 ? 'half' : percent(lumps.types)} as lumpy as real types. Neither picture is the
			whole truth.
		</p>
		<h3>Two more comparisons, in brief</h3>
		<ul class="prose terms">
			<li>
				<strong>Does adding a group to the scales help?</strong> A little. A model with both scales and two groups fits slightly
				better than scales alone, far short of what real types would give, and on children held back from the fit the improvement
				is small ({heldout.map((h) => h.toFixed(1)).join(' and ')} in the same units, on later years and on 2025). We call this
				at most one soft division.
			</li>
			<li>
				<strong>Does any number of groups fit as well as scales?</strong> No. Allowing for model size, two scales fit the answers
				better than any number of groups from one to eight, and a third, smaller scale of medical and sensory conditions fits
				better again.
			</li>
		</ul>
		<p class="prose">The charts and numbers for both are on the <a href="{resolve('methods/')}#models">Methods page</a>.</p>
	</section>

	<section class="wide step" id="meaning" aria-labelledby="meaning-h">
		<p class="role">Step 6 of 6. The answer, what the groups add, and what this cannot say.</p>
		<h2 id="meaning-h">What it means</h2>
		<p class="prose">
			Among the autistic children aged 6 to 17 in this survey, the diagnoses parents report are spread mostly along two scales,
			one developmental and language, one mental health and behavior. The spread is lumpier than two smooth scales alone, with at
			most one soft division on top. It is not four cleanly separate types. The four groups are a summary of where children sit
			on the scales.
		</p>

		<h3>What the groups add, and what they do not</h3>
		<p class="look">
			What to look for: each dot is the share of one group with that outcome, as the parent reported it. The groups differ, most
			of all on the parent's rating of severity.
		</p>
		<OutcomeCheck outcomes={data.outcomes} model={data.model} part="rates" />
		<p class="prose after-figure">
			None of these three answers was used in the sorting, and the groups differ on all of them. Going without needed care is a
			failure of access, and it and emergency visits are both more common where more mental-health and behavioral diagnoses are
			reported.
		</p>
		<p class="prose">
			How can groups differ this much while the label adds little? Because the groups are built from the diagnoses. Once you know
			how many diagnoses a child has, the group label improves a prediction of the parent's severity rating by
			{signed(gains.severity.label)}; the two scale scores improve it by {signed(gains.severity.scores)}. For the other two
			outcomes the label does no better than the count. Nothing here predicts these outcomes well: all 18 answers together beat
			the simple count by less than 5%.
		</p>

		<h3>What to take from this</h3>
		<div class="readers">
			<div>
				<h4>If you are autistic, or the parent of an autistic child</h4>
				<p>
					A group here is a summary of a set of survey answers. It is not a kind of person, and nothing on this site can tell you
					which group anyone is in. The rates above are averages over thousands of children and predict nothing for any one child.
					Every answer came from a parent; autistic people's own accounts are not in these data.
				</p>
			</div>
			<div>
				<h4>If you work with autistic children</h4>
				<p>
					When a family brings a "type of autism" to a meeting, the child's own diagnoses, strengths and needs say more than the
					type does. In these data a group label added almost nothing once the diagnoses were known. Fewer reported diagnoses can
					mean less access to diagnosis as well as fewer conditions, so a short list is not evidence that a child needs less.
				</p>
			</div>
			<div>
				<h4>If you read autism news</h4>
				<p>
					When a study reports types, ask whether its checks would also pass on data with no types in it. That says nothing against
					the 2025 study of four subtypes, which used different data (detailed trait measures and genetics) and which we did not
					test. It is a question worth asking of any such study.
				</p>
			</div>
			<div>
				<h4>If you do this kind of research</h4>
				<p>
					For groups built from co-occurring diagnoses, replication and stability were not evidence of types here: a sorting method
					cuts a smooth spread into stable pieces. Run each validation check on data simulated with no groups before reading a pass
					as support. A <a href="{resolve('methods/')}#reuse">short recipe</a> is on the Methods page.
				</p>
			</div>
		</div>

		<h3>What this cannot say</h3>
		<p class="prose">
			These are diagnoses a parent reports in one survey, which depend on access to specialists as well as on the child. They are
			not a measure of autistic traits or of how much support a child needs, and the only severity measure is one question put to
			parents. The models are fit without survey weights, so they describe the children surveyed. The made-up comparisons rest on
			{sets} sets of each kind, and neither made-up picture matches the real children exactly. This is a class project and has
			not been peer reviewed.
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
		max-width: 60rem;
		font-size: clamp(1.7rem, 3.6vw, 2.6rem);
		line-height: 1.15;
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
	.byline {
		margin: 0.75rem 0 1.25rem;
		font-size: var(--step--1);
		color: var(--ink-2);
		max-width: 46rem;
	}
	.lede + .lede {
		margin-top: 0.9rem;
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
