<!--
	Three answers the sorting never saw, as weighted shares with design-based 95% intervals:
	by group, and by thirds of each of the two scales. Side by side so the reader can see
	which scale each answer follows, and that the groups' differences are the scales'.
-->
<script lang="ts">
	import type { Extras, Model } from '#lib/data.ts';
	import { GROUP_COLORS, percent } from '#lib/groups.ts';
	import { linear } from '#lib/scale.ts';

	let { outcomes, model, only }: { outcomes: Extras['outcomes']; model: Model; only?: 'by_group' } = $props();

	const ROWS = [
		{ key: 'severity', label: 'Parent chose "severe" for the child\'s autism' },
		{ key: 'forgone_care', label: 'Needed health care and did not get it' },
		{ key: 'er_visits', label: 'Visited an emergency room in the past year' }
	];
	const W = 300;
	const scale = (left: number) => linear([0, 0.4], [left, W - 30]);
	const TICKS = [0, 0.1, 0.2, 0.3, 0.4];
	const LANE = 13;
	const PANELS = [
		{ id: 'by_group', title: 'By group' },
		{ id: 'by_developmental', title: 'By place on the developmental and language scale' },
		{ id: 'by_mental_health', title: 'By place on the mental-health and behavioral scale' }
	] as const;
	const panels = $derived(only ? PANELS.filter((p) => p.id === only) : PANELS);
</script>

<div class="panels" class:single={only !== undefined}>
	{#each panels as panel}
		<figure>
			<figcaption>{panel.title}</figcaption>
			{#each ROWS as row}
				{@const shares = outcomes[row.key][panel.id]}
				{@const x = scale(panel.id === 'by_group' ? 6 : 66)}
				<p class="label">{row.label}</p>
				<svg viewBox="0 0 {W} {shares.length * LANE + 16}" role="img" aria-label="{row.label}, {panel.title.toLowerCase()}: {shares.map((s, i) => `${panel.id === 'by_group' ? model.classes[i].short_name : s.label} ${percent(s.share)}`).join(', ')}">
					{#each TICKS as t}
						<line x1={x(t)} x2={x(t)} y1="0" y2={shares.length * LANE} stroke="var(--rule)" />
						<text x={x(t)} y={shares.length * LANE + 12} text-anchor="middle" class="tick">{percent(t)}</text>
					{/each}
					{#each shares as s, i}
						{@const color = panel.id === 'by_group' ? GROUP_COLORS[i] : '#1c2230'}
						<line x1={x(s.low)} x2={x(s.high)} y1={i * LANE + LANE / 2} y2={i * LANE + LANE / 2} stroke={color} stroke-width="2" stroke-opacity="0.55" />
						<circle cx={x(s.share)} cy={i * LANE + LANE / 2} r="4" fill={color} stroke="#fff" stroke-width="1" />
						<text x={x(s.high) + 5} y={i * LANE + LANE / 2 + 3.5} class="value">{percent(s.share)}</text>
						{#if panel.id !== 'by_group'}<text x="0" y={i * LANE + LANE / 2 + 3.5} class="value">{s.label}</text>{/if}
					{/each}
				</svg>
			{/each}
		</figure>
	{/each}
</div>
<ul class="key">
	{#each model.classes as group, i}
		<li><span class="swatch" style:background={GROUP_COLORS[i]}></span>{group.short_name}</li>
	{/each}
</ul>
<p class="note">
	Estimated shares of US children aged 6 to 17 whose parent reports a current autism diagnosis, using the survey's weights and
	pooling 2016 to 2024. Lines are 95% intervals that account for the survey's design. All three are a parent's report.
</p>

<style>
	.panels {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 1.5rem 2rem;
	}
	.panels.single {
		grid-template-columns: minmax(0, 1fr);
	}
	.single figcaption,
	.single .label {
		min-height: 0;
	}
	figure {
		margin: 0;
	}
	figcaption {
		font-weight: 600;
		margin-bottom: 0.25rem;
		min-height: 2.9em;
		line-height: 1.3;
	}
	.label {
		margin: 0.7rem 0 0.2rem;
		font-size: var(--step--1);
		min-height: 2.6em;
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
	.value {
		font-size: 9.5px;
		fill: var(--ink);
		white-space: pre;
	}
	.key {
		display: flex;
		flex-wrap: wrap;
		gap: 0.3rem 1.25rem;
		list-style: none;
		padding: 0;
		margin: 0.9rem 0 0;
		font-size: var(--step--1);
	}
	.swatch {
		display: inline-block;
		width: 0.7rem;
		height: 0.7rem;
		border-radius: 50%;
		margin-right: 0.35rem;
	}
	.note {
		margin-top: 0.6rem;
		max-width: 48rem;
		font-size: var(--step--1);
		color: var(--ink-2);
	}
	@media (max-width: 56rem) {
		.panels {
			grid-template-columns: minmax(0, 1fr);
		}
	}
</style>
