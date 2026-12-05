<!--
	The estimated spread of children over the two scales, with no bell curve assumed, for
	simulated children with two scales, simulated children with four scales, the real
	children and simulated children built from four types. One ink scale across all panels:
	a darker square holds a larger share of that set's children. The real panel names its
	densest spots by the diagnoses most children there would have reported.
-->
<script lang="ts">
	import type { Extras, Simulations } from '#lib/data.ts';
	import { CONDITION_SHORT, INK, percent } from '#lib/groups.ts';

	type Key = 'two_scales' | 'four_scales' | 'real' | 'four_types' | 'matched_smooth_bell' | 'matched_four_types' | 'matched_two_bells';
	interface Props {
		spread: Extras['spread'];
		/** Step 22's maps for the matched kinds, which the matched_* keys draw from. */
		matched?: Simulations['spread_matched'];
		/** Which panels to draw, in order; all four fitted-to-everyone panels by default. */
		show?: Key[];
		/** Leave out the long note under the panels. */
		brief?: boolean;
	}
	let { spread, matched = null, show = ['two_scales', 'four_scales', 'real', 'four_types'], brief = false }: Props = $props();

	const LIMIT = 2.6;
	const ALL = [
		{ key: 'two_scales', title: 'Simulated: two scales, smooth bell', color: INK },
		{ key: 'four_scales', title: 'Simulated: four scales, smooth bell', color: INK },
		{ key: 'real', title: 'The real children', color: INK },
		{ key: 'four_types', title: 'Simulated: four fixed types', color: INK },
		{ key: 'matched_smooth_bell', title: 'Simulated: scales, smooth bell', color: INK },
		{ key: 'matched_four_types', title: 'Simulated: four types like ours', color: INK },
		{ key: 'matched_two_bells', title: 'Simulated: scales, two bells', color: INK }
	] as const;
	const lookup = (key: Key) => (key.startsWith('matched_') ? matched?.[key.slice(8) as 'four_types' | 'smooth_bell' | 'two_bells'] : spread[key as 'real']);
	const PANELS = $derived(
		show
			.map((key) => ({ ...ALL.find((p) => p.key === key)!, set: lookup(key) }))
			.filter((p): p is (typeof ALL)[number] & { set: NonNullable<ReturnType<typeof lookup>> } => Boolean(p.set))
	);

	const top = $derived(Math.max(...PANELS.flatMap((p) => p.set.points.map((pt) => pt[2]))));
	const px = (v: number) => ((v + LIMIT) / (2 * LIMIT)) * 100;
	const inside = (pt: [number, number, number]) => Math.abs(pt[0]) <= LIMIT && Math.abs(pt[1]) <= LIMIT;
	const size = $derived((spread.real.step / (2 * LIMIT)) * 100);
	const spotName = (common: string[]) =>
		common.length === 0
			? 'few reported diagnoses'
			: `${common.length > 4 ? 'both kinds: ' : ''}${common.slice(0, common.length > 4 ? 5 : 4).map((flag) => CONDITION_SHORT[flag] ?? flag).join(', ')}${common.length > 5 ? ' and more' : ''}`;
</script>

<p class="axes">
	In every map, more developmental and language diagnoses lie to the right and more mental-health and behavioral ones toward the top.
	Darker squares hold more children, on one ink scale for all the maps.
</p>
<div class="panels" style:--count={PANELS.length}>
	{#each PANELS as panel}
		{@const set = panel.set}
		<figure class:real={panel.key === 'real'}>
			<figcaption>
				<span class="title" style:color={panel.key === 'real' ? 'var(--ink)' : 'var(--ink-2)'}>{panel.title}</span>
				<span class="number">{Math.round(set.gain)}</span>
				<span class="unit">clumping score</span>
			</figcaption>
			<svg viewBox="0 0 100 100" role="img" aria-label="{panel.title}: clumping score {Math.round(set.gain)}; {percent(set.densest20)} of children in the 20 densest spots">
				<rect width="100" height="100" fill="#fff" />
				{#each set.points.filter(inside) as [x, y, w]}
					<rect x={px(x) - size / 2} y={100 - px(y) - size / 2} width={size} height={size} fill={panel.color} fill-opacity={Math.min(1, Math.sqrt(w / top))} />
				{/each}
				{#if panel.key === 'real'}
					{#each spread.spots as spot, i}
						<circle cx={px(spot.x)} cy={100 - px(spot.y)} r="5.2" fill="none" stroke="#1c2230" stroke-width="0.45" />
						<text x={px(spot.x)} y={100 - px(spot.y) - 6.5} text-anchor="middle" class="mark">{i + 1}</text>
					{/each}
				{/if}
			</svg>
		</figure>
	{/each}
</div>
<ol class="spots">
	{#each spread.spots as spot}
		<li><strong>{percent(spot.share)}</strong> of the real children. Most there would report: {spotName(spot.common)}</li>
	{/each}
</ol>
{#if !brief}<p class="note">
	Each square is a place on the two scales (developmental and language across, mental health and behavior up; more reported
	diagnoses toward the right and top). Darker squares hold more of that survey's children, on one ink scale for every panel. Each
	simulated panel is one survey. An estimate like this always shows some clustering, even for a smooth spread, and 18 yes-or-no
	answers cannot resolve fine detail, so a single panel proves little: read the panels against each other, and against the
	measure for every simulated survey below.
</p>{/if}

<style>
	.panels {
		display: grid;
		grid-template-columns: repeat(var(--count, 4), minmax(0, 1fr));
		gap: clamp(0.5rem, 1.5vw, 1.25rem);
	}
	figure {
		margin: 0;
	}
	figcaption {
		display: grid;
		grid-template-columns: auto 1fr;
		align-items: baseline;
		gap: 0 0.4rem;
		margin-bottom: 0.4rem;
	}
	.title {
		grid-column: 1 / -1;
		font-size: var(--step--1);
		font-weight: 600;
		min-height: 2.6em;
	}
	.number {
		font-size: var(--step-2);
		font-weight: 600;
		line-height: 1;
	}
	.unit {
		font-size: var(--step--1);
		color: var(--ink-2);
	}
	svg {
		display: block;
		width: 100%;
		border: 1px solid var(--rule);
	}
	.real svg {
		border-color: var(--ink);
	}
	.mark {
		font-size: 6px;
		font-weight: 600;
		fill: #1c2230;
	}
	.spots {
		margin: 0.9rem 0 0;
		padding-left: 1.3rem;
		font-size: var(--step--1);
		columns: 2;
		column-gap: 2rem;
		max-width: 46rem;
	}
	.axes {
		margin: 0 0 0.6rem;
		max-width: 48rem;
		font-size: var(--step--1);
		color: var(--ink-2);
	}
	.note {
		margin-top: 0.75rem;
		max-width: 48rem;
		font-size: var(--step--1);
		color: var(--ink-2);
	}
	@media (max-width: 44rem) {
		.panels {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
		.spots {
			columns: 1;
		}
	}
	@media (max-width: 34rem) {
		.title {
			min-height: 3.9em;
		}
		.number {
			font-size: var(--step-1);
		}
	}
</style>
