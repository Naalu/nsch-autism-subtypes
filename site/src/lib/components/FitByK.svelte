<!--
	How many groups: the penalized fit (BIC, lower is better) of the group model at each
	number of groups, against two and three continuous scales; and how well the least stable
	group holds together under resampling at each number of groups.
-->
<script lang="ts">
	import type { Evidence } from '#lib/data.ts';

	/** Which chart to draw: the fit, the resampling stability, or both side by side. */
	let { evidence, part = 'both' }: { evidence: Evidence; part?: 'fit' | 'stability' | 'both' } = $props();

	const classes = $derived(
		evidence.model_comparison.filter((m) => m.family === 'latent class' && m.size >= 3).sort((a, b) => a.size - b.size)
	);
	const scales = $derived(
		evidence.model_comparison.filter((m) => m.family === 'latent trait' && (m.size === 2 || m.size === 3)).sort((a, b) => a.size - b.size)
	);
	const stability = $derived([...evidence.stability.real].sort((a, b) => a.k - b.k));

	const W = 420;
	const H = 220;
	const M = { top: 12, right: 92, bottom: 30, left: 62 };
	const yMin = 104900;
	const yMax = 107900;
	const sx = (k: number) => M.left + ((k - 3) / 5) * (W - M.left - M.right);
	const sy = (bic: number) => M.top + (1 - (bic - yMin) / (yMax - yMin)) * (H - M.top - M.bottom);
	const thousands = (v: number) => v.toLocaleString('en-US', { maximumFractionDigits: 0 });

	const SW = 420;
	const SH = 150;
	const SM = { top: 12, right: 92, bottom: 30, left: 62 };
	const STABLE = 0.75;
	const bx = (k: number) => SM.left + ((k - 3.5) / 5) * (SW - SM.left - SM.right);
	const by = (j: number) => SM.top + (1 - j) * (SH - SM.top - SM.bottom);
</script>

<div class="fit" class:single={part !== 'both'}>
	{#if part !== 'stability'}
	<figure>
		<figcaption>Misfit, with a penalty for model size (lower is better)</figcaption>
		<svg viewBox="0 0 {W} {H}" role="img" aria-label="Penalized fit by number of groups: {classes.map((m) => `${m.size} groups ${thousands(m.bic)}`).join(', ')}; two scales {thousands(scales[0].bic)}; three scales {thousands(scales[1].bic)}">
			{#each [105000, 106000, 107000] as tick}
				<line x1={M.left} x2={W - M.right} y1={sy(tick)} y2={sy(tick)} class="grid" />
				<text x={M.left - 6} y={sy(tick)} class="tick" text-anchor="end" dominant-baseline="middle">{thousands(tick)}</text>
			{/each}
			{#each scales as s}
				<line x1={M.left} x2={W - M.right} y1={sy(s.bic)} y2={sy(s.bic)} class="scale-line" />
				<text x={W - M.right + 6} y={sy(s.bic)} class="label" dominant-baseline="middle">{s.size} scales</text>
			{/each}
			<polyline points={classes.map((m) => `${sx(m.size)},${sy(m.bic)}`).join(' ')} class="path" />
			{#each classes as m}
				<circle cx={sx(m.size)} cy={sy(m.bic)} r={m.size === 4 ? 5 : 3.5} class="dot" class:four={m.size === 4}>
					<title>{m.size} groups: {thousands(m.bic)}</title>
				</circle>
				<text x={sx(m.size)} y={H - 10} class="tick" text-anchor="middle">{m.size}</text>
			{/each}
			<text x={W - M.right + 6} y={sy(classes[classes.length - 1].bic)} class="label" dominant-baseline="middle">groups</text>
		</svg>
		<p class="axis">Number of groups</p>
	</figure>
	{/if}

	{#if part !== 'fit'}
	<figure>
		<figcaption>How well the least stable group holds together when the children are resampled</figcaption>
		<svg viewBox="0 0 {SW} {SH}" role="img" aria-label="Overlap of the least stable group by number of groups: {stability.map((s) => `${s.k} groups ${s.min_jaccard.toFixed(2)}`).join(', ')}">
			{#each [0, 0.5, 1] as tick}
				<text x={SM.left - 6} y={by(tick)} class="tick" text-anchor="end" dominant-baseline="middle">{tick.toFixed(1)}</text>
			{/each}
			<line x1={SM.left} x2={SW - SM.right} y1={by(STABLE)} y2={by(STABLE)} class="scale-line" />
			<text x={SW - SM.right + 6} y={by(STABLE)} class="label" dominant-baseline="middle">usual bar, 0.75</text>
			{#each stability as s}
				<rect x={bx(s.k) - 12} y={by(s.min_jaccard)} width="24" height={by(0) - by(s.min_jaccard)} class="bar" class:four={s.k === 4} rx="2">
					<title>{s.k} groups: {s.min_jaccard.toFixed(2)}</title>
				</rect>
				<text x={bx(s.k)} y={by(s.min_jaccard) + 13} class="inside" text-anchor="middle">{s.min_jaccard.toFixed(2)}</text>
				<text x={bx(s.k)} y={SH - 10} class="tick" text-anchor="middle">{s.k}</text>
			{/each}
		</svg>
		<p class="axis">Number of groups</p>
	</figure>
	{/if}
</div>

<style>
	.fit {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 1.5rem 2.5rem;
		max-width: 56rem;
		margin-top: 1rem;
	}
	.fit.single {
		grid-template-columns: minmax(0, 28rem);
	}
	@media (max-width: 46rem) {
		.fit {
			grid-template-columns: minmax(0, 1fr);
		}
	}
	figure {
		margin: 0;
	}
	figcaption {
		font-size: var(--step--1);
		font-weight: 600;
		margin-bottom: 0.4rem;
	}
	svg {
		display: block;
		width: 100%;
		height: auto;
	}
	.axis {
		font-size: var(--step--1);
		color: var(--ink-2);
		text-align: center;
		margin: 0;
	}
	.grid {
		stroke: var(--rule);
	}
	.scale-line {
		stroke: var(--ink);
		stroke-dasharray: 4 3;
	}
	.path {
		fill: none;
		stroke: #6b7280;
		stroke-width: 1.5;
	}
	.dot {
		fill: #fff;
		stroke: var(--ink);
		stroke-width: 1.5;
	}
	.dot.four,
	.bar.four {
		fill: var(--ink);
	}
	.bar {
		fill: #8a919d;
	}
	.tick,
	.label {
		font-size: 11px;
		fill: var(--ink-2);
		font-family: var(--font);
	}
	.label {
		fill: var(--ink);
	}
	.inside {
		font-size: 11px;
		font-weight: 600;
		fill: #fff;
		font-family: var(--font);
	}
</style>
