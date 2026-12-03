<!--
	What the groups predict: each outcome's rate by group, and how much each way of
	describing a child improves prediction on the 2025 survey over a plain count of diagnoses.
-->
<script lang="ts">
	import type { Model, Outcomes } from '#lib/data.ts';
	import { improvementOverCount, PREDICTORS } from '#lib/evidence.ts';
	import { GROUP_COLORS, percent } from '#lib/groups.ts';

	/** Which part to draw: the rates by group, the prediction table, or both. */
	let { outcomes, model, part = 'both' }: { outcomes: Outcomes; model: Model; part?: 'rates' | 'prediction' | 'both' } = $props();

	const LABELS: Record<string, string> = {
		severity: 'Parent rates autism as severe',
		forgone_care: 'Needed health care and did not get it',
		er_visits: 'At least one emergency room visit'
	};
	const keys = Object.keys(LABELS);
	const MAX = 0.35;
	const W = 300;
	const x = (v: number) => 14 + (v / MAX) * (W - 24);
	const signed = (v: number) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(1)}%`;
</script>

<div class="outcomes" class:single={part !== 'both'}>
	{#if part !== 'prediction'}
	<figure>
		<figcaption>Share of each group with each outcome, among the children surveyed. Lines show the uncertainty in each share (95% intervals).</figcaption>
		<ul class="legend">
			{#each model.classes as g, i}
				<li><span class="key" style:background={GROUP_COLORS[i]}></span>{g.short_name}</li>
			{/each}
		</ul>
		{#each keys as key}
			{@const o = outcomes.outcomes[key]}
			<div class="row">
				<p class="label">{LABELS[key]}</p>
				<svg viewBox="0 0 {W} 34" role="img" aria-label="{LABELS[key]}: {o.by_class.map((c, i) => `${model.classes[i].short_name} ${percent(c.share)}`).join(', ')}">
					{#each [0, 0.1, 0.2, 0.3] as tick}
						<line x1={x(tick)} x2={x(tick)} y1="2" y2="32" class="grid" />
					{/each}
					{#each model.classes as g, i}
						{@const c = o.by_class.find((b) => b.class === g.name)}
						{#if c}
							<line x1={x(c.low)} x2={x(c.high)} y1={8 + i * 6} y2={8 + i * 6} stroke={GROUP_COLORS[i]} stroke-width="2" />
							<circle cx={x(c.share)} cy={8 + i * 6} r="3.5" fill={GROUP_COLORS[i]} stroke="#fff" stroke-width="1">
								<title>{g.short_name}: {percent(c.share)} ({percent(c.low)} to {percent(c.high)})</title>
							</circle>
						{/if}
					{/each}
				</svg>
			</div>
		{/each}
		<div class="row axis-row">
			<span></span>
			<svg viewBox="0 0 {W} 14" aria-hidden="true">
				{#each [0, 0.1, 0.2, 0.3] as tick}
					<text x={x(tick)} y="11" text-anchor="middle" class="tick">{percent(tick)}</text>
				{/each}
			</svg>
		</div>
	</figure>
	{/if}

	{#if part !== 'rates'}
	<figure>
		<figcaption>Improvement over counting diagnoses, predicting the 2025 survey</figcaption>
		<table>
			<thead>
				<tr>
					<td></td>
					{#each keys as key}<th scope="col">{LABELS[key]}</th>{/each}
				</tr>
			</thead>
			<tbody>
				{#each PREDICTORS as predictor, p}
					<tr>
						<th scope="row">{predictor.label}</th>
						{#each keys as key}
							{@const v = improvementOverCount(outcomes.heldout_2025, key)[p].percent}
							<td class="num" class:worse={v < 0}>{signed(v)}</td>
						{/each}
					</tr>
				{/each}
			</tbody>
		</table>
		<p class="note">Percent reduction in prediction error (log loss) against a model that only counts a child's diagnoses; a minus sign means worse than the count. None of these models saw the 2025 survey.</p>
	</figure>
	{/if}
</div>

<style>
	.outcomes {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
		gap: 1.5rem 2.5rem;
		max-width: 60rem;
		margin-top: 1rem;
		font-size: var(--step--1);
	}
	.outcomes.single {
		grid-template-columns: minmax(0, 32rem);
	}
	@media (max-width: 52rem) {
		.outcomes {
			grid-template-columns: minmax(0, 1fr);
		}
	}
	figure {
		margin: 0;
	}
	figcaption {
		font-weight: 600;
		margin-bottom: 0.4rem;
	}
	.legend {
		list-style: none;
		padding: 0;
		margin: 0 0 0.5rem;
		display: flex;
		flex-wrap: wrap;
		gap: 0.2rem 1rem;
	}
	.key {
		display: inline-block;
		width: 0.6rem;
		height: 0.6rem;
		border-radius: 50%;
		margin-right: 0.35rem;
	}
	.row {
		display: grid;
		grid-template-columns: 9rem minmax(0, 1fr);
		gap: 0.75rem;
		align-items: center;
		margin-top: 0.4rem;
	}
	.label {
		margin: 0;
		line-height: 1.3;
	}
	@media (max-width: 40rem) {
		.row {
			grid-template-columns: minmax(0, 1fr);
			gap: 0.1rem;
		}
		.axis-row span {
			display: none;
		}
	}
	svg {
		display: block;
		width: 100%;
		height: auto;
	}
	.grid {
		stroke: var(--rule);
	}
	.tick {
		font-size: 11px;
		fill: var(--ink-2);
		font-family: var(--font);
	}
	table {
		border-collapse: collapse;
		width: 100%;
	}
	thead th {
		font-weight: 600;
		text-align: right;
		vertical-align: bottom;
		padding: 0 0 0.4rem 0.6rem;
		line-height: 1.25;
	}
	tbody th {
		text-align: left;
		font-weight: 400;
		padding: 0.3rem 0.5rem 0.3rem 0;
		border-top: 1px solid var(--rule);
	}
	td {
		text-align: right;
		padding: 0.3rem 0 0.3rem 0.6rem;
		border-top: 1px solid var(--rule);
	}
	td.worse {
		color: var(--ink-2);
	}
	.note {
		color: var(--ink-2);
		margin-top: 0.6rem;
	}
</style>
