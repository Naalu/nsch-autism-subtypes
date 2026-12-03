<!--
	Missed health care, two ways side by side: by group, in the group colors, and by how many
	diagnoses a child has, in ink. Each row is a weighted share with its 95% interval. The two
	panels rise the same way, so the reader sees that the gap needs no subtype to describe it.
-->
<script lang="ts">
	import { GROUP_COLORS, INK, percent } from '#lib/groups.ts';

	import type { DesignShare } from '#lib/data.ts';

	interface Props {
		byGroup: DesignShare[];
		groupNames: string[];
		/** Shares by number of diagnoses, each with its label ("0 or 1", ...). */
		byCount: DesignShare[];
	}
	let { byGroup, groupNames, byCount }: Props = $props();

	const MAX = 0.4;
	const W = 260;
	const PAD = 6;
	const x = (v: number) => PAD + (Math.min(v, MAX) / MAX) * (W - 2 * PAD);
	const TICKS = [0, 0.1, 0.2, 0.3];

	const panels = $derived([
		{ title: 'By group', rows: byGroup.map((r, i) => ({ ...r, label: groupNames[i], color: GROUP_COLORS[i] })) },
		{ title: 'By number of diagnoses', rows: byCount.map((r) => ({ ...r, label: r.label ?? '', color: INK })) }
	]);
</script>

<figure class="care">
	<p class="title">Went without health care they needed in the past year</p>
	<div class="panels">
		{#each panels as panel}
			<div class="panel">
				<p class="panel-title">{panel.title}</p>
				{#each panel.rows as row}
					<div class="row">
						<span class="label">{row.label}</span>
						<svg viewBox="0 0 {W} 20" role="img" aria-label="{row.label}: {percent(row.share)}, 95% interval {percent(row.low)} to {percent(row.high)}">
							<line x1={x(row.low)} x2={x(row.high)} y1="10" y2="10" stroke={row.color} stroke-width="2" />
							<circle cx={x(row.share)} cy="10" r="5" fill={row.color} />
							<text x={x(row.high) + 6} y="14.5" class="value">{percent(row.share)}</text>
						</svg>
					</div>
				{/each}
				<div class="row axis" aria-hidden="true">
					<span></span>
					<svg viewBox="0 0 {W} 14">
						{#each TICKS as t}<text x={x(t)} y="11" text-anchor="middle">{Math.round(t * 100)}%</text>{/each}
					</svg>
				</div>
			</div>
		{/each}
	</div>
	<figcaption>
		Weighted to US autistic children aged 6 to 17, with 95% intervals; not adjusted for insurance or income. Counting a child's
		diagnoses shows the same rise as the groups do.
	</figcaption>
</figure>

<style>
	.care {
		margin: 1.5rem 0;
		max-width: 60rem;
		font-size: var(--step--1);
	}
	.title {
		font-weight: 600;
		margin: 0 0 0.6rem;
	}
	.panels {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 1rem 2.5rem;
	}
	.panel-title {
		margin: 0 0 0.3rem;
		color: var(--ink-2);
	}
	.row {
		display: grid;
		grid-template-columns: 11rem minmax(0, 1fr);
		gap: 0.6rem;
		align-items: center;
		padding: 0.15rem 0;
	}
	.label {
		line-height: 1.2;
	}
	.value {
		font-size: 13px;
		font-weight: 600;
		fill: var(--ink);
		font-family: var(--font);
		font-variant-numeric: tabular-nums;
	}
	svg {
		display: block;
		width: 100%;
		height: auto;
		overflow: visible;
	}
	.axis text {
		font-size: 11px;
		fill: var(--ink-2);
		font-family: var(--font);
	}
	figcaption {
		margin-top: 0.6rem;
		color: var(--ink-2);
		max-width: 46rem;
	}
	@media (max-width: 44rem) {
		.panels {
			grid-template-columns: minmax(0, 1fr);
		}
		.row {
			grid-template-columns: 7.5rem minmax(0, 1fr);
		}
		.axis text,
		.value {
			font-size: 18px;
		}
	}
</style>
