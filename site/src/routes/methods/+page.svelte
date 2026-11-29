<script lang="ts">
	import { checkRows, mixtureRows, shapeRow } from '#lib/evidence.ts';
	import { percent } from '#lib/groups.ts';

	let { data } = $props();

	const REPO = 'https://github.com/Naalu/nsch-autism-subtypes';
	const PAPER = `${REPO}/tree/main/paper`;
	const NSCH = 'https://www.census.gov/programs-surveys/nsch.html';

	const v = (key: string) => data.numbers[key].value;
	const count = (x: number) => Math.round(x).toLocaleString('en-US');
	const two = (x: number) => x.toFixed(2);
	const span = (xs: number[], f: (x: number) => string) => `${f(Math.min(...xs))} to ${f(Math.max(...xs))}`;

	const rows = $derived.by(() => {
		const replication = checkRows(data.evidence.replication).map((r) => ({
			check: r.label,
			statistic: 'Adjusted Rand index',
			real: two(r.real),
			none: span(r.noGroups, two),
			four: span(r.fourGroups, two)
		}));
		const noGroupsJaccard = data.evidence.stability.simulated?.find((s) => s.data === 'continuum' && s.k === 4)?.min_jaccard;
		const shape = shapeRow(data.evidence.shape);
		const { gain, placed } = mixtureRows(data.evidence.mixture);
		const whole = (x: number) => Math.round(x).toString();
		return [
			...replication,
			{
				check: "Fit again on 'ever told' answers instead of current ones",
				statistic: 'Adjusted Rand index',
				real: two(v('ari_ever_told')),
				none: '',
				four: ''
			},
			{
				check: 'Resample the children 200 times; least stable group',
				statistic: 'Bootstrap Jaccard',
				real: two(v('least_stable_jaccard_k4')),
				none: noGroupsJaccard ? two(noGroupsJaccard) : '',
				four: ''
			},
			{ check: shape.label, statistic: 'Log-likelihood gain', real: whole(shape.real), none: span(shape.noGroups, whole), four: span(shape.fourGroups, whole) },
			{
				check: gain.label,
				statistic: 'Log-likelihood gain',
				real: gain.real.toFixed(1),
				none: span(gain.noGroups, (x) => x.toFixed(1)),
				four: span(gain.fourGroups, (x) => x.toFixed(1))
			},
			{ check: placed.label, statistic: 'Share', real: percent(placed.real), none: span(placed.noGroups, (x) => percent(x)), four: span(placed.fourGroups, (x) => percent(x)) }
		];
	});

	const bic = $derived.by(() => {
		const of = (family: string, size: number) => data.evidence.model_comparison.find((m) => m.family === family && m.size === size)?.bic ?? NaN;
		const bestClass = Math.min(...data.evidence.model_comparison.filter((m) => m.family === 'latent class').map((m) => m.bic));
		return { two: of('latent trait', 2), three: of('latent trait', 3), bestClass, k4: of('latent class', 4) };
	});
</script>

<svelte:head>
	<title>Methods and paper: Subtypes or scales?</title>
</svelte:head>

<article class="wide">
	<header class="intro">
		<h1>Methods and paper</h1>
		<p class="prose">
			The story leaves out the statistics. This page has them, briefly. The <a href={PAPER}>paper</a> has everything, and the
			<a href={REPO}>repository</a> has the code that produced every number on this site.
		</p>
	</header>

	<section aria-labelledby="data">
		<h2 id="data">Data</h2>
		<p class="prose">
			The <a href={NSCH}>National Survey of Children's Health</a>, public-use files for 2016 to 2025. We kept children aged 6 to 17
			whose parent reports a current autism diagnosis: {count(data.context.funnel.n_selected_all_years)} children, of whom
			{count(v('children'))} from 2016 to 2024 answered all 18 condition questions and form the fitting sample. The
			{count(v('children_2025'))} complete answers from 2025 were set aside before any model was fit and used once, as a forward test.
		</p>
		<p class="prose">
			Each of the 18 conditions is coded yes when the parent says a provider has ever said the child has it and the child has it now;
			for cerebral palsy, blood disorders, Down syndrome, hearing and vision problems the survey asks only the first question. The
			children have {v('mean_conditions').toFixed(1)} of the 18 on average, {percent(v('share_with_any_condition'))} have at least
			one, and they show {count(v('distinct_profiles'))} distinct combinations. Survey weights are used only to describe how common
			each group is among US children; every model is fit unweighted.
		</p>
	</section>

	<section aria-labelledby="models">
		<h2 id="models">Models</h2>
		<ul class="prose">
			<li>
				<strong>Latent class analysis</strong> with 1 to 8 classes: each class has its own rate for each condition, and conditions are
				independent within a class. We fit it with our own EM implementation in NumPy; the StepMix library reproduces its four-class
				solution at an adjusted Rand index of 0.99.
			</li>
			<li>
				<strong>Latent trait models</strong> with 1 to 4 continuous dimensions, on the same likelihood: each condition's chance rises
				smoothly with the child's position on the dimensions. Two dimensions give the developmental-language and mental-health scales.
			</li>
			<li>
				<strong>Factor mixture models</strong>: the two-dimensional trait model with 2 to 4 groups on top, each group with its own
				center on the scales.
			</li>
			<li><strong>k-means</strong> on the same answers, as an independent second method.</li>
		</ul>
		<p class="prose">
			By the Bayesian information criterion (lower is better), two scales score {count(bic.two)} and three score {count(bic.three)};
			the best number of classes scores {count(bic.bestClass)}, and four classes {count(bic.k4)}.
		</p>
	</section>

	<section aria-labelledby="checks">
		<h2 id="checks">Every check, real against made up</h2>
		<p class="prose">
			The checks and their pass lines were written down before any model was fit, in the repository's first commit. Every check was
			then rerun on five survey-sized datasets simulated from the fitted two-scale model, which has no groups, and five simulated from
			the fitted four-class model, so each real result can be read against what each kind of data produces.
		</p>
		<!-- The table scrolls sideways on a phone; a scrollable region must be reachable by keyboard. -->
		<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
		<div class="table-wrap" role="region" aria-label="Table of checks; scrolls sideways on small screens" tabindex="0">
			<table>
				<thead>
					<tr>
						<th scope="col">Check</th>
						<th scope="col">Statistic</th>
						<th scope="col">Real children</th>
						<th scope="col">No groups (5 sets)</th>
						<th scope="col">Four groups (5 sets)</th>
					</tr>
				</thead>
				<tbody>
					{#each rows as row}
						<tr>
							<th scope="row">{row.check}</th>
							<td>{row.statistic}</td>
							<td class="num">{row.real}</td>
							<td class="num">{row.none || 'not run'}</td>
							<td class="num">{row.four || 'not run'}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<p class="note">The resampling comparison for data with no groups is from one simulated set.</p>
	</section>

	<section aria-labelledby="published">
		<h2 id="published">What this site publishes</h2>
		<p class="prose">
			The site's data files are written by <code>make site-data</code> and checked by tests. They hold each child's position on the
			two scales and their set of 18 answers, in shuffled order, with no household, state, survey year, age, sex or weight. Years
			appear only as counts over patches of the map, and outcomes only as rates by group.
		</p>
	</section>

	<section aria-labelledby="reproduce">
		<h2 id="reproduce">Reproduce it</h2>
		<p class="prose">
			Python 3.11 or later with uv, and Node 22.17 or later for this site. The analysis table is committed, so downloading the survey
			files is optional; the full sweep takes 5 to 7 hours, mostly resampling.
		</p>
		<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
		<pre tabindex="0" aria-label="Commands to reproduce the analysis"><code>git clone {REPO}
cd nsch-autism-subtypes
uv sync --group dev
make fit         # latent class models, 1 to 8 classes
make sweep       # every check at 4 to 8 classes, and the figures
make site-data   # this site's data files
cd site && npm ci && npm run dev</code></pre>
	</section>

	<section aria-labelledby="credits">
		<h2 id="credits">Credits</h2>
		<p class="prose">
			Chris Reger and Haley Berger, for CS 472/572 (Unsupervised Learning) at Northern Arizona University, fall 2026. Data from the
			National Survey of Children's Health, run by the US Census Bureau for the Maternal and Child Health Bureau. Built with NumPy,
			SciPy, StepMix and scikit-learn for the analysis, and SvelteKit, d3-quadtree and IBM Plex for this site.
		</p>
	</section>
</article>

<style>
	article {
		padding-block: clamp(2rem, 5vw, 3.5rem) 1rem;
	}
	section {
		padding-top: 2.25rem;
	}
	ul {
		padding-left: 1.2rem;
		max-width: 40rem;
	}
	li {
		margin-bottom: 0.6rem;
	}
	.table-wrap {
		overflow-x: auto;
		max-width: 62rem;
	}
	table {
		border-collapse: collapse;
		font-size: var(--step--1);
		width: 100%;
	}
	th,
	td {
		text-align: left;
		padding: 0.45rem 0.75rem 0.45rem 0;
		border-top: 1px solid var(--rule);
		vertical-align: top;
	}
	thead th {
		border-top: 0;
		font-weight: 600;
		vertical-align: bottom;
	}
	tbody th {
		font-weight: 400;
		min-width: 14rem;
	}
	.note {
		font-size: var(--step--1);
		color: var(--ink-2);
		margin-top: 0.6rem;
	}
	pre {
		background: #fff;
		border: 1px solid var(--rule);
		border-radius: 4px;
		padding: 0.9rem 1rem;
		overflow-x: auto;
		font-size: var(--step--1);
		max-width: 40rem;
	}
	code {
		font-family: 'IBM Plex Mono', ui-monospace, monospace;
	}
</style>
