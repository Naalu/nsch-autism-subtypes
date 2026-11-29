<script lang="ts">
	import FitByK from '#lib/components/FitByK.svelte';
	import OutcomeCheck from '#lib/components/OutcomeCheck.svelte';
	import OutcomePanels from '#lib/components/OutcomePanels.svelte';
	import ReplicationStrip from '#lib/components/ReplicationStrip.svelte';
	import SpreadPanels from '#lib/components/SpreadPanels.svelte';
	import YearMaps from '#lib/components/YearMaps.svelte';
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

	const sets = $derived(checkRows(data.evidence.replication)[0].noGroups.length);
	const mixture = $derived(mixtureRows(data.evidence.mixture));
	const mixtureSets = $derived(mixture.gain.noGroups.length);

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
		<nav aria-label="On this page" class="toc">
			<a href="#glossary">Glossary</a>
			<a href="#data">Data</a>
			<a href="#models">Models</a>
			<a href="#checks">Every check</a>
			<a href="#years">By survey year</a>
			<a href="#outcomes">Outcomes</a>
			<a href="#limits">Limits</a>
			<a href="#reproduce">Reproduce it</a>
		</nav>
	</header>

	<section aria-labelledby="glossary">
		<h2 id="glossary">Glossary</h2>
		<p class="prose">The story's plain words, and the technical terms they stand for.</p>
		<dl>
			<div><dt id="g-group">Group</dt><dd>What a sorting method produces. Technical term: class, or cluster.</dd></div>
			<div><dt id="g-type">Type</dt><dd>A kind of child that exists whether or not anyone sorts. Also called a subtype. Groups are evidence of types only if data without types would not produce them.</dd></div>
			<div><dt id="g-scale">Scale</dt><dd>A continuous score built from the 18 answers; more reported diagnoses of one kind move a child further along it. Technical term: latent trait, dimension, or factor.</dd></div>
			<div><dt id="g-reported">Reported diagnosis</dt><dd>A condition a parent says a provider has diagnosed. It reflects access to diagnosis as well as the child.</dd></div>
			<div><dt id="g-lca">Latent class analysis</dt><dd>The sorting method used here. It supposes a set number of hidden groups, each with its own rate for every diagnosis, and estimates those rates and each child's probability of belonging to each group.</dd></div>
			<div><dt id="g-trait">Latent trait model</dt><dd>The scales model. Each diagnosis becomes more likely as a child's position on the scales rises, with no groups anywhere.</dd></div>
			<div><dt id="g-kmeans">k-means</dt><dd>A second, simpler sorting method, used to check whether a different method finds the same groups.</dd></div>
			<div><dt id="g-agreement">Agreement</dt><dd>How alike two sortings of the same children are, from 0 (no better than chance) to 1 (identical). Technical term: adjusted Rand index. By a common rule of thumb, 0.65 and up is moderate and 0.8 and up is good.</dd></div>
			<div><dt id="g-resampling">Resampling</dt><dd>Drawing a new sample of the same size from the children at random, with some drawn twice and some left out, and sorting again. Technical term: bootstrap. A group's overlap with itself across 200 resamples is its Jaccard stability; 0.75 and up counts as stable.</dd></div>
			<div><dt id="g-pass">Pass mark</dt><dd>The score a check has to reach, written down before any model was fit.</dd></div>
			<div><dt id="g-madeup">Simulated children</dt><dd>Survey-sized sets of answers generated by computer from a fitted model: from the two scales, which have no groups, or from the four groups treated as separate types. Technical term: simulated data, or a parametric bootstrap.</dd></div>
			<div><dt id="g-lumpiness">Lumpiness</dt><dd>How much better a free-form spread of children over the scales fits than a smooth bell curve. Technical term: log-likelihood gain of a nonparametric over a normal latent distribution.</dd></div>
			<div><dt id="g-bic">Misfit with a penalty for size</dt><dd>A score that rewards a model for fitting the answers and charges it for every quantity it estimates, so that a bigger model does not win automatically. Lower is better. Technical term: Bayesian information criterion (BIC).</dd></div>
			<div><dt id="g-weights">Survey weights</dt><dd>Numbers supplied with the survey that make its children represent all US children. Used here only to say how common each group is.</dd></div>
		</dl>
	</section>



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
		<p class="prose">
			The story uses two scales although three fit better. The third scale, of medical and sensory conditions, is smaller, and
			the four groups lie along the first two, which can also be drawn on a page. The comparison with groups comes out the same
			either way: any number of scales from two up fits better than any number of groups up to eight.
		</p>
		<FitByK evidence={data.evidence} part="fit" />
		<p class="note">
			A gap of 10 or more in this score is conventionally treated as strong evidence for the lower model. Two scales beat the best
			number of groups by {count(bic.bestClass - bic.two)} and four groups by {count(bic.k4 - bic.two)}.
		</p>
		<h3>How four groups was chosen</h3>
		<p class="prose">
			Four is the largest number at which every group keeps a mean overlap of at least 0.75 with itself across 200 resamples.
		</p>
		<FitByK evidence={data.evidence} part="stability" />
	</section>

	<section aria-labelledby="checks">
		<h2 id="checks">Every check, real against simulated</h2>
		<p class="prose">
			The checks and their pass lines were written down before any model was fit, in the repository's first commit. Every check was
			then rerun on survey-sized datasets simulated from the fitted two-scale model, which has no groups, and from the fitted
			four-class model, so each real result can be read against what each kind of data produces. The agreement checks and the
			lumpiness measure use {sets} simulated sets of each kind; the two factor-mixture rows use {mixtureSets}. Ranges are the lowest
			and highest value across sets. The pass mark is 0.65 for the adjusted Rand index and 0.75 for bootstrap Jaccard.
		</p>
		<h3 id="made-up">How the simulated children were generated</h3>
		<p class="prose">
			Each simulated set has one row per real child. For the no-groups sets, a position on the two scales is drawn for each child
			from a standard normal distribution, and the 18 answers are drawn from the fitted latent trait model at that position. For
			the real-types sets, a class is drawn for each child with the fitted class shares, and the 18 answers are drawn independently
			with that class's fitted rates. Each row keeps the real child's survey year and age, so the held-out-year, 2025 and age-band
			splits are the real splits, and every check then runs exactly as it does on the real data, including a fresh four-class fit.
			The simulated types are therefore as distinct as the fitted classes, not more. Seeds are fixed in the scripts.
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
						<th scope="col">Simulated, no types</th>
						<th scope="col">Simulated, four types</th>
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
		<p class="note">
			The resampling comparison for data with no groups is from one simulated set. The k-means check does not separate the two
			kinds of data: sets with real types also score below its pass mark. The share placed with confidence varies so widely
			across no-groups sets that it is weak evidence either way.
		</p>
		<h3>Groups on top of the scales</h3>
		<p class="prose">
			A factor mixture model has both: the two scales, with two or more groups on them. On the real children a second group
			improves the log-likelihood by {mixture.gain.real.toFixed(1)}, more than in any no-groups set and far less than in sets
			with real types. Third and fourth groups do not improve the penalized fit.
		</p>
		<ReplicationStrip
			rows={[mixture.gain]}
			domain={[0.3, 400]}
			log
			ticks={[1, 10, 100]}
			format={(v) => (v < 10 ? v.toFixed(1) : Math.round(v).toString())}
			tickFormat={(v) => v.toString()}
			note="Log-likelihood gain from adding one group to the two scales, on a logarithmic axis: each gridline is ten times the one before."
		/>
		<h3 id="spread">Where children pile up, with no bell curve assumed</h3>
		<p class="prose">
			The lumpiness number on the story page comes from an estimate of where children sit on the two scales that lets the answers
			decide the shape (a nonparametric maximum-likelihood estimate of the latent distribution, with the model's other parameters
			held fixed). Lumpiness is the log-likelihood this estimate gains over a standard normal distribution. One set of each
			simulated kind is drawn beside the real children.
		</p>
		<SpreadPanels spread={data.extras.spread} />
		<h3 id="reuse">Reuse this: check your checks on a simulated null</h3>
		<ol class="prose">
			<li>Fit your clustering model (here, latent class analysis) and a continuous alternative with no clusters (here, a latent trait model).</li>
			<li>Simulate many datasets of the same size from each fitted model (a parametric bootstrap), keeping the real covariates your checks split on.</li>
			<li>Run every validation check on every simulated dataset exactly as on the real data.</li>
			<li>A check supports clusters only if the two simulated ranges separate and the real value falls with the clustered one.</li>
		</ol>
		<p class="prose">
			The code is <code>scripts/15_replication_calibration.py</code> for the agreement checks and
			<code>scripts/14_shape_and_stability.py</code> for lumpiness and stability, both in the <a href={REPO}>repository</a> under the
			MIT license. The main analysis is frozen at the tag <code>analysis-freeze</code>; the simulated comparisons were rerun afterwards with more sets and the same seeds scheme.
		</p>
	</section>

	<section aria-labelledby="years">
		<h2 id="years">The groups by survey year</h2>
		<p class="prose">
			The four-group model fit on all years, shown one survey year at a time, with each group's estimated share of US autistic
			children aged 6 to 17 in that year. Because one model places every year's children, this shows whether the mix of groups
			shifts over time. It is not a test of whether the groups come back when fit separately; the held-out rows of the table
			above are.
		</p>
		<YearMaps years={data.years} model={data.model} />
	</section>

	<section aria-labelledby="outcomes">
		<h2 id="outcomes">Outcomes the models never saw</h2>
		<p class="prose">
			Three outcomes were kept out of every model: whether the parent rates the child's autism as severe, whether the child went
			without needed health care, and whether the child visited an emergency room. Each was predicted on the 2025 children from
			models trained on 2016 to 2024, and scored against a baseline that knows only how many diagnoses a child has.
		</p>
		<OutcomeCheck outcomes={data.outcomes} model={data.model} part="prediction" />
		<h3 id="outcomes-scales">How each outcome follows the scales</h3>
		<p class="prose">
			The same three outcomes by group and by thirds of each scale. The parent's severity rating rises with developmental and
			language diagnoses; going without care and emergency visits rise with mental-health and behavioral diagnoses. The
			differences between groups are these two gradients, cut into four.
		</p>
		<OutcomePanels outcomes={data.extras.outcomes} model={data.model} />
	</section>

	<section aria-labelledby="limits">
		<h2 id="limits">Limits</h2>
		<ul class="prose">
			<li>The answers are diagnoses a parent reports, in a survey that sees each child once. They cannot show change over time.</li>
			<li>Only children with all 18 answers are fit: {count(v('children'))} of {count(data.context.funnel.n_main_2016_2024)} in 2016 to 2024, and {count(v('children_2025'))} of {count(data.context.funnel.n_2025)} in 2025.</li>
			<li>Models are fit without survey weights, so they describe the surveyed children; weights enter only for the group shares.</li>
			<li>The simulated comparisons rest on {sets} simulated sets for the agreement checks and lumpiness, {mixtureSets} for the factor mixture, and one for resampling. A lowest-to-highest range is a rough guide, not an interval.</li>
			<li>Group shares and the outcome rates by group and by scale use survey weights, with intervals that account for the survey's design. Counts of children, the prediction comparison and every model are unweighted and describe the children surveyed.</li>
			<li>The words for conditions and for severity are the survey's. "Autistic children" is used deliberately; many autistic people prefer it.</li>
			<li>Latent class analysis assumes diagnoses are unrelated within a group. Where that fails, it adds groups to absorb the leftover association, which is one way a smooth spread comes out as several groups.</li>
			<li>This is a class project and has not been peer reviewed.</li>
		</ul>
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
	.toc {
		display: flex;
		flex-wrap: wrap;
		gap: 0.4rem 1.25rem;
		margin-top: 1rem;
		font-size: var(--step--1);
	}
	dl {
		max-width: 46rem;
		margin: 1rem 0 0;
	}
	dl > div {
		display: grid;
		grid-template-columns: 12rem minmax(0, 1fr);
		gap: 0.25rem 1.5rem;
		padding-block: 0.6rem;
		border-top: 1px solid var(--rule);
		scroll-margin-top: 1rem;
	}
	dt {
		font-weight: 600;
		scroll-margin-top: 1rem;
	}
	dd {
		margin: 0;
		font-size: var(--step--1);
	}
	dl > div:has(dt:target) {
		background: #fff;
		box-shadow: -0.75rem 0 0 #fff, 0.75rem 0 0 #fff;
	}
	@media (max-width: 40rem) {
		dl > div {
			grid-template-columns: minmax(0, 1fr);
		}
	}
	h3 {
		margin-top: 1.75rem;
		scroll-margin-top: 1rem;
	}
	ol {
		padding-left: 1.2rem;
		max-width: 40rem;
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
