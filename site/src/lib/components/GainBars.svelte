<!--
	How much each description of a child sharpens a prediction beyond counting the child's
	diagnoses: the group label, the two scale positions, and all 18 answers, for three answers
	the sorting never saw, predicted for the 2025 children. Bars left of zero do worse than
	the count.
-->
<script lang="ts">
	import { linear } from '#lib/scale.ts';

	interface Row {
		label: string;
		group: number;
		scales: number;
		all: number;
	}
	let { rows }: { rows: Row[] } = $props();

	const W = 380;
	const LEFT = 118;
	const BAR = 15;
	const x = linear([-3, 5], [LEFT, W - 40]);
	const TICKS = [-2, 0, 2, 4];
	const KINDS = [
		{ key: 'group', name: 'Group label', fill: '#8d93a0' },
		{ key: 'scales', name: 'Two scale positions', fill: '#475063' },
		{ key: 'all', name: 'All 18 answers', fill: '#1c2230' }
	] as const;
	const signed = (v: number) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(1)}%`;
</script>

<figure>
	<figcaption>How much each description cuts the error of a guess that only counts diagnoses</figcaption>
	{#each rows as row}
		<p class="label">{row.label}</p>
		<svg viewBox="0 0 {W} {KINDS.length * BAR + 16}" role="img" aria-label="{row.label}: {KINDS.map((k) => `${k.name} ${signed(row[k.key])}`).join(', ')}">
			{#each TICKS as t}
				<line x1={x(t)} x2={x(t)} y1="0" y2={KINDS.length * BAR} stroke={t === 0 ? '#1c2230' : 'var(--rule)'} />
				<text x={x(t)} y={KINDS.length * BAR + 12} text-anchor="middle" class="tick">{t === 0 ? 'count' : `${t > 0 ? '+' : '−'}${Math.abs(t)}%`}</text>
			{/each}
			{#each KINDS as kind, i}
				{@const v = row[kind.key]}
				<text x="0" y={i * BAR + BAR / 2 + 3.5} class="name">{kind.name}</text>
				<rect x={Math.min(x(0), x(v))} y={i * BAR + 2.5} width={Math.abs(x(v) - x(0))} height={BAR - 5} fill={kind.fill} />
				<text x={v >= 0 ? x(v) + 4 : x(v) - 4} y={i * BAR + BAR / 2 + 3.5} text-anchor={v >= 0 ? 'start' : 'end'} class="value">{signed(v)}</text>
			{/each}
		</svg>
	{/each}
	<p class="note">
		Each answer was predicted for the 2025 children from models fit on earlier years. Right of the line is better than counting
		diagnoses; left is worse. Error is log loss.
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
		margin: 0.7rem 0 0.2rem;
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
		font-size: 9.5px;
		fill: var(--ink);
	}
	.note {
		margin-top: 0.6rem;
		font-size: var(--step--1);
		color: var(--ink-2);
	}
</style>
