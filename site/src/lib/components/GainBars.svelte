<!--
	How much each description of a child sharpens a prediction beyond counting the child's
	diagnoses, for three answers the sorting never saw, predicted for the 2025 children. One bar
	per description with its 95% interval from 200 refits; bars left of zero do worse than the
	count. Group descriptions are navy, the scale description green, as in every other chart.
-->
<script lang="ts">
	import { linear } from '#lib/scale.ts';
	import { INK, WORLD } from '#lib/groups.ts';

	interface Bar {
		name: string;
		value: number;
		low: number;
		high: number;
	}
	interface Row {
		label: string;
		bars: Bar[];
	}
	let { rows }: { rows: Row[] } = $props();

	const W = 400;
	const LEFT = 138;
	const BAR = 17;
	const x = linear([-4, 7], [LEFT, W - 44]);
	const TICKS = [-4, -2, 0, 2, 4, 6];
	const FILL: Record<string, { fill: string; stroke: string }> = {
		'Group label': { fill: WORLD.types, stroke: WORLD.types },
		'Count and group label': { fill: '#fff', stroke: WORLD.types },
		'Two scale positions': { fill: WORLD.scales, stroke: WORLD.scales },
		'All 18 answers': { fill: '#8a8f99', stroke: '#8a8f99' } // grey: black is kept for the real children everywhere
	};
	const signed = (v: number) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(1)}%`;
	const height = (row: Row) => row.bars.length * BAR + 16;
</script>

<figure>
	<figcaption>Does knowing the group help? Error cut beyond a guess that only counts diagnoses</figcaption>
	{#each rows as row}
		<p class="label">{row.label}</p>
		<svg
			viewBox="0 0 {W} {height(row)}"
			role="img"
			aria-label="{row.label}: {row.bars.map((b) => `${b.name} ${signed(b.value)} (95% interval ${signed(b.low)} to ${signed(b.high)})`).join(', ')}"
		>
			{#each TICKS as t}
				<line x1={x(t)} x2={x(t)} y1="0" y2={row.bars.length * BAR} stroke={t === 0 ? INK : 'var(--rule)'} stroke-width={t === 0 ? 1.2 : 0.8} />
				{#if t % 4 === 0}
					<text x={x(t)} y={row.bars.length * BAR + 12} text-anchor="middle" class="tick">{t === 0 ? 'same as count' : `${t > 0 ? '+' : '−'}${Math.abs(t)}%`}</text>
				{/if}
			{/each}
			{#each row.bars as bar, i}
				{@const style = FILL[bar.name] ?? { fill: INK, stroke: INK }}
				{@const mid = i * BAR + BAR / 2}
				<text x="0" y={mid + 3.5} class="name">{bar.name}</text>
				<rect
					x={Math.min(x(0), x(bar.value))}
					y={i * BAR + 3.5}
					width={Math.abs(x(bar.value) - x(0))}
					height={BAR - 7}
					fill={style.fill}
					stroke={style.stroke}
					stroke-width="1.2"
				/>
				<line x1={x(bar.low)} x2={x(bar.high)} y1={mid} y2={mid} class="interval" />
				<line x1={x(bar.low)} x2={x(bar.low)} y1={mid - 3} y2={mid + 3} class="interval" />
				<line x1={x(bar.high)} x2={x(bar.high)} y1={mid - 3} y2={mid + 3} class="interval" />
				<text x={Math.max(x(bar.high), x(0)) + 4} y={mid + 3.5} class="value">{signed(bar.value)}</text>
			{/each}
		</svg>
	{/each}
	<p class="note">
		Each answer was predicted for the 2025 children from models fit on earlier years. Right of the line is better than counting
		diagnoses; left is worse. The thin lines are 95% intervals. Error is log loss.
	</p>
</figure>

<style>
	figure {
		margin: 0;
	}
	figcaption {
		font-weight: 600;
		line-height: 1.3;
		margin-bottom: 0.25rem;
	}
	.label {
		margin: 0.8rem 0 0.2rem;
		font-size: var(--step--1);
		line-height: 1.3;
	}
	svg {
		display: block;
		width: 100%;
	}
	.tick {
		font-size: 9px;
		fill: var(--ink-2);
	}
	.name,
	.value {
		font-size: 10px;
		fill: var(--ink);
		font-variant-numeric: tabular-nums;
	}
	.interval {
		stroke: var(--ink);
		stroke-width: 1;
	}
	.note {
		margin-top: 0.6rem;
		font-size: var(--step--1);
		color: var(--ink-2);
	}
	@media (max-width: 40rem) {
		.tick {
			font-size: 11px;
		}
		.name,
		.value {
			font-size: 12px;
		}
	}
</style>
