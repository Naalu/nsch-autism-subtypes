<script lang="ts">
	import Checklist from '#lib/components/Checklist.svelte';
	import ChecksChart from '#lib/components/ChecksChart.svelte';
	import FitBars from '#lib/components/FitBars.svelte';
	import GainBars from '#lib/components/GainBars.svelte';
	import KindStrip from '#lib/components/KindStrip.svelte';
	import OutcomePanels from '#lib/components/OutcomePanels.svelte';
	import ReplicationStrip from '#lib/components/ReplicationStrip.svelte';
	import SpreadPanels from '#lib/components/SpreadPanels.svelte';
	import { improvementOverCount, lowestBySet, mixtureRows, realBeats, simulationRows } from '#lib/evidence.ts';
	import { percent, WORLD } from '#lib/groups.ts';
	import { resolve } from '$app/paths';

	let { data } = $props();

	const REPO = 'https://github.com/Naalu/nsch-autism-subtypes';
	const sim = $derived(data.simulations);
	const extras = $derived(data.extras);
	const MARK = $derived(sim.pass_mark);
	const v = (key: string) => data.numbers[key].value;
	const count = (x: number) => Math.round(x).toLocaleString('en-US');
	const range = (xs: number[], digits = 0) => `${Math.min(...xs).toFixed(digits)} to ${Math.max(...xs).toFixed(digits)}`;

	// Replication: every kind of no-type set, chosen by the reader; the story's kind first.
	const noTypeKinds = $derived(Object.keys(sim.kinds).filter((k) => k.startsWith('no_types')));
	let picked = $state<string | null>(null);
	const kind = $derived(picked ?? sim.main);
	const rows = $derived(simulationRows(sim, kind));
	const lowest = $derived({ none: lowestBySet(sim, kind), types: lowestBySet(sim, sim.types_main), eight: sim.kinds.eight_types_age_year ? lowestBySet(sim, 'eight_types_age_year') : undefined });
	const passing = (k: string, check: string) => sim.kinds[k].scores[check].filter((x) => x >= MARK).length;
	const passingAll = (k: string) => lowestBySet(sim, k).filter((x) => x >= MARK).length;
	const table = $derived(
		Object.keys(sim.kinds).map((k) => ({ key: k, kind: sim.kinds[k], beats: realBeats(sim, k) }))
	);

	// Lumpiness on the two drawn scales, every kind, and measured directly on four scales.
	const lumpy = (key: string) => (extras.lumpiness[key] as number[] | undefined) ?? [];
	const shape = (k: string) => data.evidence.shape.filter((r) => r.data === k).map((r) => r.improvement);
	const kinds = $derived(
		[
			{ label: 'No types: two scales', values: shape('continuum'), color: WORLD.scales },
			{ label: 'No types: three scales', values: lumpy('three_scales'), color: WORLD.scales },
			{ label: 'No types: four scales', values: lumpy('four_scales'), color: WORLD.scales },
			{ label: 'No types: four scales, changing with age and era', values: sim.lumpy_scales ?? [], color: WORLD.scales },
			{ label: 'No types: smoothed copy of the real two-scale spread (an earlier check)', values: lumpy('smooth'), color: WORLD.scales },
			{ label: 'No types: blurred copy of the real four-scale spread', values: sim.lumpy_blurred ?? [], color: WORLD.scales },
			{ label: 'No types: four scales, spread of two bells', values: sim.lumpy_two_bells ?? [], color: WORLD.scales },
			{ label: `Eight types${sim.lumpy_matched ? ', changing with age and era' : ''}`, values: sim.lumpy_types?.['8 types'] ?? [], color: WORLD.types, square: true },
			{ label: `Six types${sim.lumpy_matched ? ', changing with age and era' : ''}`, values: sim.lumpy_types?.['6 types'] ?? [], color: WORLD.types, square: true },
			{ label: 'Four types, changing with age and era', values: sim.lumpy_matched ? (sim.lumpy_types?.['4 types'] ?? []) : [], color: WORLD.types, square: true },
			{ label: 'Four fixed types, fitted once to everyone', values: shape('classes'), color: WORLD.types, square: true }
		].filter((k) => k.values.length > 0)
	);
	const direct = $derived(sim.direct);
	const mixture = $derived(mixtureRows(data.evidence.mixture));

	// Outcomes predicted for 2025.
	const gains = $derived(
		Object.fromEntries(
			['severity', 'forgone_care', 'er_visits'].map((o) => {
				const found = improvementOverCount(data.outcomes.heldout_2025, o);
				const of = (m: string) => found.find((r) => r.model === m)!.percent;
				return [o, { label: of('class'), scores: of('factor scores'), all: of('all 18 flags') }];
			})
		)
	);
	const gainRows = $derived(
		[
			{ label: 'Parent chose "severe" for the child\'s autism', key: 'severity' },
			{ label: 'Needed health care and did not get it', key: 'forgone_care' },
			{ label: 'Visited an emergency room in the past year', key: 'er_visits' }
		].map((r) => ({ label: r.label, group: gains[r.key].label, scales: gains[r.key].scores, all: gains[r.key].all }))
	);
	const belowEveryone = $derived(sim.checks.filter((c) => sim.real[c] < Math.min(...sim.kinds.four_types.scores[c]) - 0.005).length);
	const copy = $derived(sim.copy);
	const storyKept = $derived(Math.max(...extras.followed.by_group));
	const span = (xs: number[], digits = 0) => (xs[0] === xs[1] ? xs[0].toFixed(digits) : `${xs[0].toFixed(digits)} to ${xs[1].toFixed(digits)}`);
	const COPY_ROWS = [
		{ key: 'mean_count', label: 'Diagnoses per child, on average', digits: 2, pct: false },
		{ key: 'none_share', label: 'Share with none of the 18', digits: 1, pct: true },
		{ key: 'distinct_rows', label: 'Distinct rows of answers', digits: 0, pct: false },
		{ key: 'followed_count', label: 'Children with exactly ADHD and anxiety', digits: 0, pct: false }
	] as const;
	const bic = $derived(extras.scales_bic);
	const verdict = $derived({
		pass: {
			four: sim.kinds[sim.types_main] ? passingAll(sim.types_main) : 0,
			eight: sim.kinds.eight_types_age_year ? passingAll('eight_types_age_year') : 0,
			bell: passingAll(sim.main),
			uneven: [
				sim.kinds.two_bells ? `${passingAll('two_bells')} of 100 (two bells)` : null,
				sim.kinds.blurred_scales ? `${passingAll('blurred_scales')} of 100 (blurred copy)` : null
			].filter(Boolean) as string[]
		},
		clump: {
			four: sim.lumpy_types?.['4 types'] ? range(sim.lumpy_types['4 types']) : range(shape('classes')),
			many: range([...(sim.lumpy_types?.['6 types'] ?? []), ...(sim.lumpy_types?.['8 types'] ?? [])]),
			blurred: direct ? `${direct.smooth.filter((x) => x >= direct.real).length} of ${direct.smooth.length} reach it` : 'not run',
			blurred2d: sim.lumpy_blurred ? range(sim.lumpy_blurred) : 'not run',
			twoBells: sim.lumpy_two_bells ? range(sim.lumpy_two_bells) : null,
			bell: range(sim.lumpy_scales ?? lumpy('four_scales'))
		}
	});
	const bestClassBic = $derived(Math.min(...data.evidence.model_comparison.filter((m) => m.family === 'latent class').map((m) => m.bic)));
</script>

<svelte:head>
	<title>Evidence: Subtypes or scales?</title>
</svelte:head>

<article class="wide">
	<header class="intro">
		<h1>Evidence</h1>
		<p class="prose">
			Each claim on the <a href={resolve('/')}>story</a>, with the full figure, how it was computed, what would overturn it, and the
			work it builds on. Definitions are in the <a href="{resolve('methods/')}#glossary">glossary</a>; the
			<a href="{REPO}/tree/main/paper">paper</a> has the complete account.
		</p>
		<nav aria-label="On this page" class="toc">
			<a href="#simulations">The simulated children</a>
			<a href="#replication">Replication</a>
			<a href="#checklist">The checklist</a>
			<a href="#clumping">Clumping</a>
			<a href="#fit">Fit</a>
			<a href="#verdict">The verdict</a>
			<a href="#outcomes">Outcomes</a>
			<a href="#literature">Related work</a>
			<a href="#recipe">The recipe</a>
			<a href="#limits">Limits</a>
		</nav>
	</header>

	<section aria-labelledby="simulations">
		<h2 id="simulations">The simulated children</h2>
		<p class="prose">
			A pass on a validity test means something only if data without types would fail it. Following Hennig and Lin (2015), we
			simulate data from a fitted model that keeps every feature of the real answers that is not clustering, then run every test on
			it exactly as on the real data. Each simulated survey has one row per real child and keeps that child's age and survey year, so
			every split falls where it does for the real children.
		</p>
		<ul class="prose">
			{#each Object.entries(sim.kinds) as [key, k]}
				<li>
					<strong>{k.description}</strong> ({k.sets} surveys).
					{#if key === 'no_types_age_year'}
						A four-scale latent trait model fitted separately within each age band (6 to 11, 12 to 17) and survey era (2016 to
						2021, 2022 onward); each child's answers are drawn from the model for their own band and era. The story leads with this
						kind because it is the most realistic.
					{:else if key === 'no_types_four_scales'}
						The best-fitting latent trait model, fitted to all children; answers do not depend on age or year.
					{:else if key === 'no_types_two_scales'}
						The two-scale latent trait model the pictures are drawn on.
					{:else if key === 'four_types_age_year' || key === 'eight_types_age_year'}
						A latent class model with {key.startsWith('four') ? 'four' : 'eight'} groups fitted separately within each age band and survey
						era, so the types change with age and era as the no-type surveys do.{#if key.startsWith('eight')}&nbsp;Eight is the number of
							groups the information criterion prefers; these types overlap more than our four.{/if}
					{:else}
						Our four-group latent class model treated as true: a group is drawn for each child with the fitted shares, then answers
						with that group's fitted rates. The simulated types are exactly as distinct as the fitted groups.
					{/if}
				</li>
			{/each}
		</ul>
		<p class="prose">
			Positions on the scales are drawn from a standard normal distribution, so these surveys are smooth by construction. Surveys drawn
			from smoother versions of the real children's own spread are in the clumping section below. Seeds are fixed in the scripts.
		</p>
		{#if copy}
			<p class="prose">
				How fair a copy are the surveys with no types? Below, things anyone can count, in the real children and across {copy.sets} surveys of
				each kind. The no-type surveys match the real children about as well as surveys built from four types, and match the way diagnoses
				go together in pairs slightly better (mean gap in pair rates {copy.kinds.no_types.pair_gap.toFixed(4)}, against
				{copy.kinds.four_types.pair_gap.toFixed(4)}). Each misses one fact: the no-type surveys have more children with exactly ADHD and
				anxiety than the real survey, and the four-type surveys too few children with none of the 18.
			</p>
			<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
			<div class="table-wrap" role="region" aria-label="How well simulated surveys copy countable facts; scrolls sideways on small screens" tabindex="0">
				<table>
					<caption>Countable facts, real children against the range across {copy.sets} simulated surveys</caption>
					<thead>
						<tr><th scope="col">Fact</th><th scope="col">Real children</th><th scope="col">No types</th><th scope="col">Four types</th></tr>
					</thead>
					<tbody>
						{#each COPY_ROWS as r}
							{@const f = (x: number) => (r.pct ? 100 * x : x)}
							<tr>
								<th scope="row">{r.label}</th>
								<td class="num">{f(copy.real[r.key]).toFixed(r.digits)}{r.pct ? '%' : ''}</td>
								<td class="num">{span(copy.kinds.no_types[r.key].map(f), r.digits)}{r.pct ? '%' : ''}</td>
								<td class="num">{span(copy.kinds.four_types[r.key].map(f), r.digits)}{r.pct ? '%' : ''}</td>
							</tr>
						{/each}
						<tr>
							<th scope="row">Re-runs in which ADHD and anxiety keep their usual group</th>
							<td class="num">{storyKept} of {extras.followed.resamples}*</td>
							<td class="num">{copy.labels.no_types.row_stays} of {copy.labels.no_types.resamples}</td>
							<td class="num">{copy.labels.four_types.row_stays} of {copy.labels.four_types.resamples}</td>
						</tr>
						<tr>
							<th scope="row">Children the four-group sorting is less than 80% sure about</th>
							<td class="num">{percent(copy.labels.real.unsure_share)}</td>
							<td class="num">{percent(copy.labels.no_types.unsure_share)}</td>
							<td class="num">{percent(copy.labels.four_types.unsure_share)}</td>
						</tr>
					</tbody>
				</table>
			</div>
			<p class="note">
				*From the story's replay; a second run on the real children with different random draws gave {copy.labels.real.row_stays} of
				{copy.labels.real.resamples}. The last two rows are from one survey of each kind. Labels change near borders, and children sit near borders, in every world
				alike, so neither row tells types from scales; the story uses them only to show what a label is worth.
			</p>
		{/if}
	</section>

	<section aria-labelledby="replication">
		<h2 id="replication">Replication</h2>
		<p class="prose">
			Four tests, each the adjusted Rand index between two four-group sortings of the same children: groups built on 2016 to 2021
			against groups built on 2022 to 2024, labeling the 2022 to 2024 children; the 2016 to 2024 groups against groups built on the
			2025 survey alone; and the children aged 6 to 11, then 12 to 17, sorted on their own against the groups built on everyone.
			The pass mark of {MARK} was fixed before any model was fit. It is the lower bound of "moderate" agreement in Steinley's (2004)
			heuristics, which were derived for agreement with a known true partition; we apply them to agreement between two fitted
			partitions. The first two tests are replication in the strict sense. The age tests are consistency checks: the groups built on
			everyone include the children being tested, which makes them easier to pass.
		</p>
		<div class="kind-pick" role="group" aria-label="Which simulated surveys with no types to show">
			<span>Surveys with no types:</span>
			{#each noTypeKinds as k}
				<button type="button" aria-pressed={kind === k} onclick={() => (picked = k)}>{sim.kinds[k].description.replace('No types: ', '')}</button>
			{/each}
		</div>
		<ChecksChart {rows} {lowest} fixed={MARK} />
		<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
		<div class="table-wrap" role="region" aria-label="Pass counts by kind of simulated survey; scrolls sideways on small screens" tabindex="0">
			<table>
				<caption>Surveys passing each test at {MARK}, and (in brackets) how many of those surveys the real children score above</caption>
				<thead>
					<tr>
						<th scope="col">Simulated surveys</th>
						{#each sim.checks as check}<th scope="col">{check}</th>{/each}
						<th scope="col">All four</th>
					</tr>
				</thead>
				<tbody>
					<tr>
						<th scope="row">Real children (score)</th>
						{#each sim.checks as check}<td class="num">{sim.real[check].toFixed(3)}</td>{/each}
						<td class="num">pass</td>
					</tr>
					{#each table as row}
						<tr>
							<th scope="row">{row.kind.description}</th>
							{#each sim.checks as check}
								<td class="num">{passing(row.key, check)}{#if row.beats}&nbsp;<span class="beats">({row.beats[check]})</span>{/if}</td>
							{/each}
							<td class="num">{passingAll(row.key)} of {row.kind.sets}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<p class="prose">
			What would overturn the claim: if a realistic simulation with no types failed these tests at the rate the real children pass
			them. Making the simulation more realistic did the opposite. What the scores show depends on the comparison. Against four
			types fitted to everyone, the real children score below every survey on {['no', 'one', 'two', 'three', 'all four'][belowEveryone]}{belowEveryone > 0 && belowEveryone < 4 ? ' of the four' : ''} tests. Against four types
			that change with age and survey era, as the no-type surveys do, they fall inside the range on every test, and they do against
			eight types too. Replication on its own does not separate these children from four types, eight types or none.
		</p>
	</section>

	<section aria-labelledby="checklist">
		<h2 id="checklist">The rest of the checklist</h2>
		<p class="prose">
			Agelink van Rentergem and colleagues (2021) reviewed 156 autism subtyping studies and grouped the ways they validate subtypes
			into seven strategies. They present the list as considerations, not a quality score. Our groups on each, with how often the
			reviewed studies used it:
		</p>
		<Checklist numbers={data.numbers} />
		<p class="note">
			The second method (k-means) disagrees with the four groups ({v('ari_kmeans').toFixed(2)}), but surveys built from four true types
			fail it too, so it does not separate the two. Resampling stability (least stable group, mean Jaccard
			{v('least_stable_jaccard_k4').toFixed(2)}, against Hennig's 0.75) was also passed by a survey with no types. The checks on
			outcomes and on diagnoses ever given could not be simulated.
		</p>
	</section>

	<section aria-labelledby="clumping">
		<h2 id="clumping">Clumping</h2>
		<p class="prose">
			If children come in types, their positions on the scales pile up at a few places. We estimate the spread of positions with no
			assumed shape (a nonparametric maximum likelihood estimate of the latent distribution on a grid, with the item parameters held
			as fitted) and record how much that estimate improves the log-likelihood over a standard normal. Markon and Krueger (2006)
			proposed a related way to tell discrete from continuous latent variables. The estimate is lumpy even for smooth data, so the
			number means something only beside the same number for simulated surveys.
		</p>
		<KindStrip
			rows={kinds}
			real={extras.lumpiness.real}
			max={260}
			ticks={[0, 50, 100, 150, 200, 250]}
			realLabel="Real children:"
			axis="Log-likelihood gain over a bell curve, on the two drawn scales"
		/>
		{#if direct}
			<p class="prose after-figure">
				The same measure on four scales, the best-fitting number: real children {direct.real.toFixed(1)}; surveys from four bell-shaped
				scales {range(direct.bell, 1)}; surveys drawn from a blurred copy of the real children's own four-scale spread
				{range(direct.smooth, 1)}. {direct.bell.filter((x) => x >= direct.real).length} of {direct.bell.length} bell-shaped surveys and
				{direct.smooth.filter((x) => x >= direct.real).length} of {direct.smooth.length} blurred surveys reach the real value. Blurring the
				real spread keeps its overall shape (lopsided, heavy at the low end) and removes clumps narrower than about one standard
				deviation, so on four scales the leftover is small enough that a smooth spread of the right shape sometimes matches it.
			</p>
		{/if}
		<SpreadPanels spread={extras.spread} />
		{#if sim.spread_matched}
			<p class="prose">
				The panels above use simulated surveys fitted to all the children at once. The story's surveys change with age band and survey era;
				here is one typical survey of each of those kinds (the one whose score is closest to its kind's median), with the two-bell
				spread from the fit section below. A survey with four types does not draw as four dots: children of one type share its rates
				of the 18 diagnoses but not their answers, and different answers land at different places on the two scales, so each type spreads out, here
				into streaks. The clumping score judges this; the maps only illustrate it.
			</p>
			<SpreadPanels spread={extras.spread} matched={sim.spread_matched} show={['matched_smooth_bell', 'matched_two_bells', 'real', 'matched_four_types']} brief />
		{/if}
		<p class="prose after-figure">
			The story compares like with like: every kind of simulated survey there changes with age band and survey era, 50 surveys per kind
			(clumping takes longer to score than replication, which has 100). On that basis the real children pile up far less than surveys
			with four types and more than every survey with a smooth bell, while surveys with six or eight types bracket them. The no-type range
			depends on how the surveys are built ({range(shape('continuum'))} with two scales, {range(lumpy('four_scales'))} with four, and
			{range(sim.lumpy_scales ?? lumpy('four_scales'))} with four that change with age and era), and the real value is above all
			three. Surveys from four scales whose spread is a blurred copy of the real children's own pile up more than the real children on
			the two drawn scales{#if sim.lumpy_blurred}&nbsp;({range(sim.lumpy_blurred)}){/if}, but on four scales directly they mostly fall
			below them{#if direct}&nbsp;({direct.smooth.filter((x) => x >= direct.real).length} of {direct.smooth.length} reach the real value){/if}.
			The same world lands on opposite sides of the real children depending on how clumping is measured, so we do not lean on it.{#if sim.lumpy_two_bells}&nbsp;Surveys
				from four scales whose spread is a mix of two bells, the best-fitting model of all (see fit), pile up less than the real
				children on the two drawn scales ({range(sim.lumpy_two_bells)}; {sim.lumpy_two_bells.filter((x) => x >= extras.lumpiness.real)
					.length} of {sim.lumpy_two_bells.length} reach them).{/if}
			Four types like ours are too clumped and a smooth bell is too smooth on every version we ran. Six or eight overlapping types
			match; scales with some uneven spread between the two bells and the blurred copy might. What would
			overturn this: real children piling up as much as surveys with four types, or no more than surveys with a smooth bell.
		</p>
		<h3 id="mixture">Scales with groups on top</h3>
		<p class="prose">
			A factor mixture model has both: the two scales, with groups on them (Lubke and Neale 2006 show how comparing class, factor
			and mixture models can tell the kinds apart). On the real children a second group improves the log-likelihood by
			{mixture.gain.real.toFixed(1)}, more than any survey with no types and far less than surveys with four types. Third and fourth groups
			do not improve the penalized fit. A hybrid of this kind, mostly scales with a small amount of grouping, is one honest reading of
			the leftover.
		</p>
		<ReplicationStrip
			rows={[mixture.gain]}
			domain={[0.3, 400]}
			log
			ticks={[1, 10, 100]}
			format={(x) => (x < 10 ? x.toFixed(1) : Math.round(x).toString())}
			tickFormat={(x) => x.toString()}
			note="Log-likelihood gain from adding one group to the two scales, on a logarithmic axis: each gridline is ten times the one before."
		/>
	</section>

	<section aria-labelledby="fit">
		<h2 id="fit">Fit: scales against groups</h2>
		<p class="prose">
			The Bayesian information criterion (lower is better) for latent trait models with two to five scales and latent class models
			with one to eight groups, on the same 18 answers. Among these, four scales fit best ({count(bic['4'])}); the best number of groups scores
			{count(bestClassBic)}. Kass and Raftery (1995) describe a difference above 10 as very strong evidence; the gap is
			{count(bestClassBic - bic['4'])}. Eight groups is the best of the group models. Nine to twelve groups, fitted the same way
			(<code>scripts/03_fit_lca.py --k-min 9 --k-max 12</code>), score worse: 105,710, 105,779, 105,860 and 105,942.
		</p>
		{#if sim.spread_fit?.['2']}
			<p class="prose">
				Letting the spread on the four scales be a mix of bell curves, with every slope re-estimated (<code
					>scripts/21_mixture_spread.py</code
				>), two bells score {count(sim.spread_fit['2'])}, {count(bic['4'] - sim.spread_fit['2'])} better than one; three bells score
				worse ({count(sim.spread_fit['3'])}).{#if sim.bunch}&nbsp;The smaller bell holds {percent(
						sim.bunch.n_bunch / sim.bunch.n_children
					)} of the children, counting each child in the bell it more likely comes from. Almost none of them has ADHD, developmental
					delay, a learning disability, a speech disorder or an intellectual disability (each under 1%), against {percent(sim.bunch.rates_rest.adhd)} with ADHD among the rest; {percent(sim.bunch.rates_bunch.anxiety)} have
					anxiety. The second bell marks a pile of children at the low end of the developmental and attention scales, which may
					reflect children or how diagnoses are given.{/if}
			</p>
		{/if}
		<FitBars evidence={data.evidence} scales={bic} />
		<p class="prose after-figure">
			A latent class model with enough groups can mimic a latent trait model, so fit alone cannot rule groups out; it says that, among
			the models compared, scales describe these answers with fewer parameters. Fit and clumping do not conflict: the latent trait
			models here assume a normal spread of positions, and clumping shows the real spread is not normal. Scales with a blurred
			spread satisfy both, and the factor mixture's small gain from one group (above) fits that departure from normality as well
			as it fits separate types (Bauer and Curran 2003 show how non-normality alone produces apparent classes).
		</p>
		<h3 id="verdict">The verdict, check by check</h3>
		<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
		<div class="table-wrap" role="region" aria-label="Verdict by check and description; scrolls sideways on small screens" tabindex="0">
			<table>
				<caption>Could the real children have come from each description? Simulated surveys change with age band and survey era.</caption>
				<thead>
					<tr>
						<th scope="col">Check</th>
						<th scope="col">Four types like ours</th>
						<th scope="col">Many overlapping types</th>
						<th scope="col">Scales, unevenly filled</th>
						<th scope="col">Scales, smooth bell</th>
					</tr>
				</thead>
				<tbody>
					<tr>
						<th scope="row">Replication: surveys passing all four tests</th>
						<td>{verdict.pass.four} of 100</td>
						<td>{verdict.pass.eight} of 100 (eight types)</td>
						<td>{verdict.pass.uneven.length ? verdict.pass.uneven.join('; ') : 'Not run'}</td>
						<td>{verdict.pass.bell} of 100</td>
					</tr>
					<tr>
						<th scope="row">Clumping (real children {Math.round(extras.lumpiness.real)})</th>
						<td>Too clumped: {verdict.clump.four}</td>
						<td>Consistent: {verdict.clump.many}</td>
						<td>
							{#if verdict.clump.twoBells}Two bells: just below the real children ({verdict.clump.twoBells}).&nbsp;{/if}Blurred copy of the real spread: too
							clumped on two scales ({verdict.clump.blurred2d}); {verdict.clump.blurred} on four
						</td>
						<td>Too smooth: {verdict.clump.bell}</td>
					</tr>
					<tr>
						<th scope="row">Fit (BIC, lower is better)</th>
						<td>Worse: best groups {count(bestClassBic)}</td>
						<td>Worse, but enough groups can imitate scales</td>
						<td>Best fit: four scales with two bells{#if sim.spread_fit?.['2']}&nbsp;{count(sim.spread_fit['2'])}{/if}</td>
						<td>Second best: four scales {count(bic['4'])}</td>
					</tr>
					<tr>
						<th scope="row">Overall</th>
						<td>Ruled out</td>
						<td>Possible: in range on clumping</td>
						<td>Possible, less certain: the two spreads we built land on either side of the real children</td>
						<td>Ruled out</td>
					</tr>
				</tbody>
			</table>
		</div>
	</section>

	<section aria-labelledby="outcomes">
		<h2 id="outcomes">Outcomes the models never saw</h2>
		<p class="prose">
			Three answers were kept out of every model: whether the parent rates the child's autism as severe, whether the child went without
			needed health care in the past year, and whether the child visited an emergency room. Rates use the survey's weights, with 95%
			intervals that account for the survey's design (strata by year, state and the survey's stratum; one child per household).
		</p>
		<OutcomePanels outcomes={extras.outcomes} model={data.model} />
		<p class="prose after-figure">
			The parent's severity rating rises with developmental and language diagnoses; going without care and emergency visits rise with
			mental-health and behavioral diagnoses. The group differences are these two gradients, cut into four. Any partition of these children
			would differ on answers that go with the diagnoses it was built from, so group differences are weak evidence that groups are
			real.
		</p>
		<h3>Prediction on the 2025 survey</h3>
		<div class="narrow">
			<GainBars rows={gainRows} />
		</div>
		<p class="prose after-figure">
			Each answer was predicted for the 2025 children from models fit on 2016 to 2024 and scored by log loss against a model that knows
			only how many diagnoses a child has. The group label adds little or loses ground; the two scale positions do somewhat better. None
			of these predicts well.
		</p>
	</section>

	<section aria-labelledby="literature">
		<h2 id="literature">Related work</h2>
		<p class="prose">
			That replication and stability can be high when there are no clusters is not new. Ben-David, von Luxburg and Pál (2006) showed
			that for large samples a clustering is stable whenever its objective has a single best solution, whether or not the data have
			cluster structure; von Luxburg (2010) reviews the consequences. Hennig (2007), the source of the 0.75 stability mark, warns that
			stable clusters need not be valid. Our held-out-years test is close to Tibshirani and Walther's (2005) prediction strength, which also
			clusters two halves of the data and asks whether one half's clusters predict the other's. Latent class models are known to find
			classes in data that vary continuously, especially in large samples (Bauer and Curran 2003; Lubke and Neale 2006), and an
			estimate of a latent distribution with no assumed shape always comes out as a few discrete points (Lindsay 1983), which is why
			our clumping measure means something only beside simulated data. Choosing the number of classes is itself hard (Nylund,
			Asparouhov and Muthén 2007). The remedy we use, simulating from a fitted model with no clusters
			to calibrate a validation index, follows Hennig and Lin (2015), and is close to the null references of the gap statistic
			(Tibshirani, Walther and Hastie 2001), of SigClust (Liu and colleagues 2008), and of taxometric analysis, where the comparison
			curve fit index judges real results against simulated categorical and dimensional data matched to the sample (Ruscio and
			colleagues 2017) and of Dinga and colleagues (2019), who found that reported depression "biotypes" did not
			exceed what a single Gaussian distribution produces.
		</p>
		<p class="prose">
			In autism, co-occurring conditions have been clustered before, for example in medical claims for young children, which gave
			three clusters including one dominated by developmental delays (Vargason and colleagues 2019). Subtyping studies seldom
			replicate their groups at all: 9% of the 156 studies reviewed by Agelink van Rentergem and
			colleagues (2021) used independent replication, and 2 of the 19 reviewed by Wolfers and colleagues (2019) reported one. A
			meta-analysis of taxometric studies found dimensional results about five times as often as categorical ones, and found that
			studies calibrated against simulated comparison data were more likely to find dimensions (Haslam and colleagues 2020); autism
			versus no autism was among the few constructs with good support for a category, which is a different question from types within
			autism. Factor mixture models in autism have found hybrids of dimensions and classes (Georgiades and colleagues 2013). What we
			add is narrow: the replication tests autism subtyping relies on, calibrated against realistic data with no types, on a large
			national survey, with the result that most such data pass.
		</p>
		<ol class="refs">
			<li>Agelink van Rentergem JA, et al. (2021). Validation strategies for subtypes in psychiatry: a systematic review of research on autism spectrum disorder. <em>Clinical Psychology Review</em> 87:102033. <a href="https://doi.org/10.1016/j.cpr.2021.102033">doi</a></li>
			<li>Bauer DJ, Curran PJ (2003). Distributional assumptions of growth mixture models. <em>Psychological Methods</em> 8:338-363. <a href="https://doi.org/10.1037/1082-989X.8.3.338">doi</a></li>
			<li>Ben-David S, von Luxburg U, Pál D (2006). A sober look at clustering stability. <em>COLT</em>. <a href="https://doi.org/10.1007/11776420_4">doi</a></li>
			<li>Dinga R, et al. (2019). Evaluating the evidence for biotypes of depression. <em>NeuroImage: Clinical</em> 22:101796. <a href="https://doi.org/10.1016/j.nicl.2019.101796">doi</a></li>
			<li>Georgiades S, et al. (2013). Investigating phenotypic heterogeneity in children with autism spectrum disorder: a factor mixture modeling approach. <em>J Child Psychol Psychiatry</em> 54:206-215. <a href="https://doi.org/10.1111/j.1469-7610.2012.02588.x">doi</a></li>
			<li>Haslam N, et al. (2020). Dimensions over categories: a meta-analysis of taxometric research. <em>Psychological Medicine</em> 50:1418-1432. <a href="https://doi.org/10.1017/S003329172000183X">doi</a></li>
			<li>Hennig C (2007). Cluster-wise assessment of cluster stability. <em>Computational Statistics and Data Analysis</em> 52:258-271.</li>
			<li>Hennig C, Lin CJ (2015). Flexible parametric bootstrap for testing homogeneity against clustering and assessing the number of clusters. <em>Statistics and Computing</em> 25:821-833. <a href="https://doi.org/10.1007/s11222-015-9566-5">doi</a></li>
			<li>Kass RE, Raftery AE (1995). Bayes factors. <em>JASA</em> 90:773-795.</li>
			<li>Lindsay BG (1983). The geometry of mixture likelihoods: a general theory. <em>Annals of Statistics</em> 11:86-94. <a href="https://doi.org/10.1214/aos/1176346059">doi</a></li>
			<li>Liu Y, Hayes DN, Nobel A, Marron JS (2008). Statistical significance of clustering for high-dimension, low-sample size data. <em>JASA</em> 103:1281-1293.</li>
			<li>Litman A, et al. (2025). Decomposition of phenotypic heterogeneity in autism reveals underlying genetic programs. <em>Nature Genetics</em> 57:1611-1619. <a href="https://doi.org/10.1038/s41588-025-02224-z">doi</a></li>
			<li>Lubke GH, Neale MC (2006). Distinguishing between latent classes and continuous factors. <em>Multivariate Behavioral Research</em> 41:499-532.</li>
			<li>Markon KE, Krueger RF (2006). Information-theoretic latent distribution modeling. <em>Psychological Methods</em> 11:228-243. <a href="https://doi.org/10.1037/1082-989X.11.3.228">doi</a></li>
			<li>Nylund KL, Asparouhov T, Muthén BO (2007). Deciding on the number of classes in latent class analysis and growth mixture modeling: a Monte Carlo simulation study. <em>Structural Equation Modeling</em> 14:535-569.</li>
			<li>Ruscio J, Carney LM, Dever L, Pliskin M, Wang SB (2017). Using the comparison curve fit index (CCFI) in taxometric analyses. <em>Psychological Assessment</em>. <a href="https://doi.org/10.1037/pas0000522">doi</a></li>
			<li>Steinley D (2004). Properties of the Hubert-Arabie adjusted Rand index. <em>Psychological Methods</em> 9:386-396. <a href="https://doi.org/10.1037/1082-989X.9.3.386">doi</a></li>
			<li>Tibshirani R, Walther G (2005). Cluster validation by prediction strength. <em>Journal of Computational and Graphical Statistics</em> 14:511-528. <a href="https://doi.org/10.1198/106186005X59243">doi</a></li>
			<li>Tibshirani R, Walther G, Hastie T (2001). Estimating the number of clusters in a data set via the gap statistic. <em>JRSS B</em> 63:411-423. <a href="https://doi.org/10.1111/1467-9868.00293">doi</a></li>
			<li>Vargason T, Frye RE, McGuinness DL, Hahn J (2019). Clustering of co-occurring conditions in autism spectrum disorder during early childhood. <em>Autism Research</em> 12:1272-1285. <a href="https://doi.org/10.1002/aur.2128">doi</a></li>
			<li>von Luxburg U (2010). Clustering stability: an overview. <em>Foundations and Trends in Machine Learning</em> 2:235-274.</li>
			<li>Wolfers T, et al. (2019). From pattern classification to stratification. <em>Neuroscience and Biobehavioral Reviews</em> 104:240-254. <a href="https://doi.org/10.1016/j.neubiorev.2019.07.010">doi</a></li>
		</ol>
	</section>

	<section aria-labelledby="recipe">
		<h2 id="recipe">The recipe: check your checks</h2>
		<ol class="prose">
			<li>Fit your clustering model and a continuous alternative with no clusters (here, latent class and latent trait models).</li>
			<li>Simulate many datasets of the real size from each fitted model, keeping the real covariates your checks split on and letting answers depend on them where the real ones do.</li>
			<li>Run every validation check on every simulated dataset exactly as on the real data.</li>
			<li>Report the real value beside both simulated ranges. A check supports clusters only if the ranges separate and the real value falls with the clustered one.</li>
		</ol>
		<p class="prose">
			Code: <code>scripts/15_replication_calibration.py</code> (the replication tests, with <code>--scales</code>,
			<code>--depend-on</code> and <code>--types-k</code>), <code>scripts/14_shape_and_stability.py</code> and
			<code>scripts/18_smooth_nulls.py</code> (clumping, with <code>--class-k</code> for surveys with more types), and
			<code>scripts/19_null_checks.py</code> (how fair a copy the simulated surveys are), in the <a href={REPO}>repository</a> under the
			MIT license.
		</p>
	</section>

	<section aria-labelledby="limits">
		<h2 id="limits">Limits</h2>
		<ul class="prose">
			<li>The answers are diagnoses a parent reports, in a survey that sees each child once. They depend on access to evaluation as well as on the child, and they cannot show change over time.</li>
			<li>Only children with all 18 answers are fit: {count(v('children'))} of {count(data.context.funnel.n_main_2016_2024)} in 2016 to 2024, and {count(v('children_2025'))} of {count(data.context.funnel.n_2025)} in 2025.</li>
			<li>Models are fit without survey weights and describe the surveyed children; weights enter the group shares and the outcome rates.</li>
			<li>Replication here is across years and ages of one survey with one questionnaire, which is easier to pass than replication in an independent sample.</li>
			<li>Simulated comparisons rest on 100 surveys for replication, 50 to 100 for clumping, and fewer for the factor mixture; ranges are a guide, not intervals.</li>
			<li>Latent class analysis assumes diagnoses are unrelated within a group; where that fails it adds groups to absorb the association, one way a smooth spread comes out as groups.</li>
			<li>No autistic people or families took part in designing this, and it has not been peer reviewed.</li>
		</ul>
	</section>
</article>

<style>
	.intro {
		padding-block: clamp(2rem, 5vw, 3rem) 1rem;
	}
	.toc {
		display: flex;
		flex-wrap: wrap;
		gap: 0.4rem 1.1rem;
		margin-top: 1rem;
		font-size: var(--step--1);
	}
	section {
		padding-block: 2rem 0.5rem;
		scroll-margin-top: 3.5rem;
	}
	h3 {
		margin-top: 2rem;
	}
	.kind-pick {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem;
		margin-block: 1rem 0.25rem;
		font-size: var(--step--1);
	}
	.kind-pick button {
		font: inherit;
		color: var(--ink);
		background: #fff;
		border: 1px solid var(--rule);
		border-radius: 999px;
		padding: 0.25rem 0.8rem;
		cursor: pointer;
	}
	.kind-pick button[aria-pressed='true'] {
		background: var(--ink);
		border-color: var(--ink);
		color: #fff;
	}
	.table-wrap {
		overflow-x: auto;
		margin-block: 1rem;
	}
	table {
		border-collapse: collapse;
		font-size: var(--step--1);
		min-width: 40rem;
	}
	caption {
		text-align: left;
		color: var(--ink-2);
		padding-bottom: 0.4rem;
	}
	th,
	td {
		text-align: left;
		padding: 0.35rem 0.75rem 0.35rem 0;
		border-bottom: 1px solid var(--rule);
		vertical-align: top;
		font-weight: 400;
	}
	thead th {
		font-weight: 600;
	}
	.num {
		font-variant-numeric: tabular-nums;
		white-space: nowrap;
	}
	.beats {
		color: var(--ink-2);
	}
	.note {
		font-size: var(--step--1);
		color: var(--ink-2);
		max-width: 46rem;
	}
	.after-figure {
		margin-top: 1.25rem;
	}
	.narrow {
		max-width: 30rem;
	}
	.refs {
		font-size: var(--step--1);
		max-width: 48rem;
		padding-left: 1.25rem;
	}
	.refs li + li {
		margin-top: 0.35rem;
	}
</style>
