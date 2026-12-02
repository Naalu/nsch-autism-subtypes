<!--
	Step 4's picture: the fit score (BIC) under known truth. For each model the simulated surveys
	were built from, one mark per survey at its gap: the group model's BIC minus four scales' BIC,
	so marks left of zero favor groups and marks right of zero favor scales. The real children are
	the black line. Two panels: four groups against four scales, and eight groups against four
	scales. Groups are navy squares and no groups green circles, as in every other chart. Every
	number comes from simulations.json "matched.fit".
-->
<script lang="ts">
	import type { FitCalibration } from '#lib/data.ts';
	import { WORLD } from '#lib/groups.ts';

	interface Props {
		fit: FitCalibration;
		/** Generating models to show, top to bottom: step 26's key, the row's name, and its family. */
		rows: { key: string; name: string; family: 'groups' | 'scales' }[];
	}
	let { fit, rows }: Props = $props();

	const W = 300;
	const ROW = 44;
	const PAD = 10;
	const LO = -1000;
	const HI = 2100;
	const TICKS = [-1000, 0, 1000, 2000];
	const x = (v: number) => PAD + ((Math.max(LO, Math.min(HI, v)) - LO) / (HI - LO)) * (W - 2 * PAD);
	const PANELS = [
		{ key: 'four', title: 'Four groups minus four scales' },
		{ key: 'eight', title: 'Eight groups minus four scales' }
	] as const;
	const shown = $derived(rows.filter((r) => fit.generators[r.key]));
	const H = $derived(shown.length * ROW + 16);
	// A fixed jitter per survey, so the marks do not move between renders.
	const jitter = (i: number) => (((i * 37) % 17) / 16 - 0.5) * 14;
	const signed = (v: number) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(Math.round(v)).toLocaleString('en-US')}`;
	const color = (family: string) => (family === 'groups' ? WORLD.types : WORLD.scales);
	const describe = (panel: 'four' | 'eight') =>
		`${PANELS.find((p) => p.key === panel)!.title}: ` +
		shown
			.map((r) => {
				const g = fit.generators[r.key][panel];
				return `${r.name}, ${signed(g.low)} to ${signed(g.high)}`;
			})
			.join('; ') +
		`; real children ${signed(fit.real[panel])}.`;
</script>

<figure class="fit-strips">
	{#each PANELS as p (p.key)}
		<div class="panel">
			<p class="title">{p.title}</p>
			<svg viewBox="0 0 {W} {H + 34}" role="img" aria-label={describe(p.key)}>
				<line x1={x(0)} x2={x(0)} y1="0" y2={H} class="zero" />
				{#each shown as r, i (r.key)}
					{@const cy = i * ROW + ROW / 2 + 12}
					<text x={PAD} y={cy - 12} class="row-name" fill={color(r.family)}>{r.name}</text>
					<line x1={PAD} x2={W - PAD} y1={cy} y2={cy} class="row-rule" />
					{#each fit.generators[r.key][p.key].values as v, j (j)}
						{#if r.family === 'groups'}
							<rect x={x(v) - 2.6} y={cy + jitter(j) - 2.6} width="5.2" height="5.2" fill={color(r.family)} fill-opacity="0.5" />
						{:else}
							<circle cx={x(v)} cy={cy + jitter(j)} r="2.8" fill="none" stroke={color(r.family)} stroke-opacity="0.8" stroke-width="1" />
						{/if}
					{/each}
				{/each}
				<line x1={x(fit.real[p.key])} x2={x(fit.real[p.key])} y1="0" y2={H} class="real" />
				<text
					x={x(fit.real[p.key]) + (x(fit.real[p.key]) > W * 0.6 ? -5 : 5)}
					y="10"
					text-anchor={x(fit.real[p.key]) > W * 0.6 ? 'end' : 'start'}
					class="real-label"
					>Real children {signed(fit.real[p.key])}</text
				>
				{#each TICKS as t}
					<text x={x(t)} y={H + 14} text-anchor={t === LO ? 'start' : t === TICKS[TICKS.length - 1] && x(t) > W - 30 ? 'end' : 'middle'} class="tick"
						>{t === 0 ? '0' : signed(t)}</text
					>
				{/each}
				<text x={x(LO)} y={H + 30} class="side">← favors groups</text>
				<text x={x(HI)} y={H + 30} text-anchor="end" class="side">favors scales →</text>
			</svg>
		</div>
	{/each}
	<figcaption>
		One mark per simulated survey (50 of each model, each model fitted once to all the children): the group model's fit score minus
		four scales'. Two fits of the same model can differ by a few dozen points. The black line is the real children.
	</figcaption>
</figure>

<style>
	.fit-strips {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 0 2.5rem;
		margin: 1.5rem 0 1rem;
		max-width: 60rem;
	}
	.row-name {
		font-size: 10.5px;
		paint-order: stroke;
		stroke: var(--bg);
		stroke-width: 4px;
		stroke-linejoin: round;
	}
	.title {
		margin: 0 0 6px;
		font-size: var(--step--1);
		font-weight: 600;
		height: 20px;
	}
	svg {
		width: 100%;
		height: auto;
		overflow: visible;
	}
	.zero {
		stroke: var(--ink-2);
		stroke-width: 0.8;
		stroke-dasharray: 2 2;
	}
	.row-rule {
		stroke: var(--rule);
		stroke-width: 0.5;
	}
	.real {
		stroke: var(--ink);
		stroke-width: 2.4;
	}
	.real-label {
		font-size: 10.5px;
		fill: var(--ink);
		font-weight: 600;
	}
	.tick,
	.side {
		font-size: 10px;
		fill: var(--ink-2);
	}
	figcaption {
		grid-column: 1 / -1;
		margin-top: 0.5rem;
		font-size: var(--step--1);
		color: var(--ink-2);
		max-width: 48rem;
	}
	@media (max-width: 640px) {
		.fit-strips {
			grid-template-columns: 1fr;
		}
		.panel + .panel {
			margin-top: 1rem;
		}
	}
</style>
