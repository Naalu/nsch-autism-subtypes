<!--
	One row per kind of data, one mark per simulated set, with the median ticked and the
	real children's value drawn as a line through every row. Used for lumpiness.
-->
<script lang="ts">
	import { linear } from '#lib/scale.ts';

	interface Row {
		label: string;
		values: number[];
		color: string;
		square?: boolean;
	}
	let { rows, real, max, ticks, realLabel, axis = '', nearest }: { rows: Row[]; real: number; max: number; ticks: number[]; realLabel: string; axis?: string; nearest?: { row: number; label: string } } = $props();

	const W = 860;
	const LEFT = 250;
	const ROW = 40;
	const x = $derived(linear([0, max], [LEFT, W - 12]));
	const height = $derived(rows.length * ROW + 54);
	const median = (v: number[]) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)];
	const range = (v: number[]) => `${Math.round(Math.min(...v))} to ${Math.round(Math.max(...v))}`;
</script>

<figure>
	<svg viewBox="0 0 {W} {height}" role="img" aria-label="{realLabel} {Math.round(real)}; {rows.map((r) => `${r.label}: ${range(r.values)}`).join('; ')}">
		{#each ticks as t}
			<line x1={x(t)} x2={x(t)} y1="0" y2={rows.length * ROW} stroke="var(--rule)" />
			<text x={x(t)} y={rows.length * ROW + 14} text-anchor="middle" class="tick">{t}</text>
		{/each}
		{#each rows as row, i}
			<text x="0" y={i * ROW + ROW / 2 - 2} class="label">{row.label}</text>
			<text x="0" y={i * ROW + ROW / 2 + 12} class="range">{range(row.values)} across {row.values.length} surveys</text>
			{#each row.values as v}
				{#if row.square}
					<rect x={x(v) - 2.5} y={i * ROW + ROW / 2 - 2.5} width="5" height="5" fill={row.color} fill-opacity="0.5" />
				{:else}
					<circle cx={x(v)} cy={i * ROW + ROW / 2} r="3" fill="none" stroke={row.color} stroke-opacity="0.75" />
				{/if}
			{/each}
			<line x1={x(median(row.values))} x2={x(median(row.values))} y1={i * ROW + 8} y2={i * ROW + ROW - 8} stroke={row.color} stroke-width="2" />
		{/each}
		{#if nearest}
			{@const top = Math.max(...rows[nearest.row].values)}
			{@const y = nearest.row * ROW + 7}
			<line x1={x(top)} x2={x(real)} y1={y} y2={y} stroke="#1c2230" stroke-width="1" />
			<line x1={x(top)} x2={x(top)} y1={y - 3} y2={y + 3} stroke="#1c2230" stroke-width="1" />
			<text x={x(real) + 6} y={y + 4} class="gap">{nearest.label}</text>
		{/if}
		<text x={x(max / 2)} y={rows.length * ROW + 48} text-anchor="middle" class="tick">{axis}</text>
		<line x1={x(real)} x2={x(real)} y1="0" y2={rows.length * ROW + 18} stroke="#1c2230" stroke-width="2.5" />
		<text x={x(real) + 6} y={rows.length * ROW + 30} class="real">{realLabel} {Math.round(real)}</text>
	</svg>
	<figcaption>Clumping score of every survey made by computer, one mark per survey, with the middle one ticked. The black line is the real children.</figcaption>
</figure>

<style>
	figure {
		margin: 1.5rem 0 0;
		max-width: 56rem;
	}
	svg {
		display: block;
		width: 100%;
	}
	figcaption {
		margin-top: 0.4rem;
		font-size: var(--step--1);
		color: var(--ink-2);
	}
	.label {
		font-size: 12.5px;
		fill: var(--ink);
	}
	.range {
		font-size: 11.5px;
		fill: var(--ink-2);
	}
	.tick {
		font-size: 11px;
		fill: var(--ink-2);
	}
	.gap {
		font-size: 11.5px;
		fill: #1c2230;
	}
	.real {
		font-size: 12.5px;
		font-weight: 600;
		fill: #1c2230;
	}
</style>
