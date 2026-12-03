<!--
	Replication against bunching, the story's step 3 picture and the paper's Figure 3. Each kind
	of simulated survey is one mark: across, its median bunching score on two scales (the thin
	line shows the range of its surveys); up, the share of its surveys passing all four
	replication tests (the thin line is a 95% interval). Four groups pulled toward each other are
	joined into one path, from 0.6 of their fitted distance to the groups as fitted. The real
	children are the vertical line. Every number comes from simulations.json "matched".
-->
<script lang="ts">
	import type { Matched, MatchedKind } from '#lib/data.ts';
	import { WORLD } from '#lib/groups.ts';

	interface Props {
		matched: Matched;
	}
	let { matched }: Props = $props();

	const W = 640;
	const H = 400;
	const M = { left: 52, right: 18, top: 14, bottom: 46 };
	const XMAX = 215;
	const x = (v: number) => M.left + (v / XMAX) * (W - M.left - M.right);
	const y = (pct: number) => H - M.bottom - (pct / 100) * (H - M.top - M.bottom);
	const XTICKS = [0, 50, 100, 150, 200];
	const YTICKS = [0, 20, 40, 60, 80, 100];

	const drawable = (k: MatchedKind) => k.bunching2 !== null && k.surveys > 0;
	const path = $derived(
		matched.kinds.filter((k) => k.separation !== null && drawable(k)).sort((a, b) => (a.separation ?? 0) - (b.separation ?? 0))
	);
	const others = $derived(matched.kinds.filter((k) => k.separation === null && drawable(k)));
	const pct = (k: MatchedKind) => (100 * k.pass) / k.surveys;
	const short = (k: MatchedKind) => {
		if (k.key === 'gap_1_4') return 'Two bells, 40% apart';
		const name = k.label.replace('No groups: ', '');
		return name[0].toUpperCase() + name.slice(1);
	};
	const real = $derived(matched.real.bunching2);
	const tuned = (k: MatchedKind) => k.key === 'sep_0_9';
	// Label offsets in pixels, chosen so no label crosses the real children's line or another mark.
	const OFFSET: Record<string, [number, number, 'start' | 'end']> = {
		three_scales: [8, 14, 'start'],
		two_bells: [8, 15, 'start'],
		smooth_bell: [-9, 17, 'end'],
		six_groups: [8, 15, 'start'],
		eight_groups: [44, 20, 'start'],
		blurred_copy: [8, 15, 'start'],
		gap_1_4: [9, -9, 'start']
	};
	const color = (k: MatchedKind) => (k.family === 'groups' ? WORLD.types : WORLD.scales);
	const describe = (k: MatchedKind) =>
		`${k.label}: ${k.pass} of ${k.surveys} surveys pass all four tests (95% interval ${Math.round(100 * k.pass_interval[0])} to ${Math.round(100 * k.pass_interval[1])}%); bunching ${Math.round(k.bunching2!.low)} to ${Math.round(k.bunching2!.high)}, median ${Math.round(k.bunching2!.median)}; ${k.bunching2!.at_or_above} of ${k.bunching2!.n} at or above the real children`;
</script>

<figure class="separation">
	<svg
		viewBox="0 0 {W} {H}"
		role="img"
		aria-label="Replication pass rate against bunching. Four groups pulled toward each other rise from 0 surveys passing at 0.6 of their fitted distance to 96 as fitted, and cross the real children's bunching score of {Math.round(
			real
		)} near 0.9, where {path.find(tuned)?.pass ?? ''} of 100 pass. The kinds with no groups pass {others
			.filter((k) => k.family === 'scales')
			.map((k) => k.pass)
			.join(', ')} times. The table below gives every value."
	>
		{#each YTICKS as t}
			<line x1={M.left} x2={W - M.right} y1={y(t)} y2={y(t)} class="grid" />
			<text x={M.left - 8} y={y(t) + 4} text-anchor="end" class="tick">{t}%</text>
		{/each}
		{#each XTICKS as t}
			<text x={x(t)} y={H - M.bottom + 16} text-anchor="middle" class="tick">{t}</text>
		{/each}
		<text x={(M.left + W - M.right) / 2} y={H - 8} text-anchor="middle" class="axis">Bunching on two scales (median survey; line shows the range)</text>
		<text transform="translate(14 {(M.top + H - M.bottom) / 2}) rotate(-90)" text-anchor="middle" class="axis ytitle">Surveys passing all four tests</text>

		<line x1={x(real)} x2={x(real)} y1={M.top} y2={H - M.bottom} class="real" />
		<text x={x(real) + 6} y={H - M.bottom - 8} class="real-label">Real children, {Math.round(real)}</text>

		{#each [...path, ...others] as k (k.key)}
			{@const b = k.bunching2!}
			<line x1={x(b.low)} x2={x(Math.min(b.high, XMAX))} y1={y(pct(k))} y2={y(pct(k))} stroke={color(k)} class="whisker" />
			<line x1={x(b.median)} x2={x(b.median)} y1={y(100 * k.pass_interval[0])} y2={y(100 * k.pass_interval[1])} stroke={color(k)} class="whisker" />
		{/each}
		<polyline points={path.map((k) => `${x(k.bunching2!.median)},${y(pct(k))}`).join(' ')} class="path" />
		{#each path as k (k.key)}
			{@const cx = x(k.bunching2!.median)}
			{@const cy = y(pct(k))}
			<rect x={cx - 5} y={cy - 5} width="10" height="10" fill={tuned(k) ? '#fff' : WORLD.types} stroke={WORLD.types} stroke-width="1.6" class="mark">
				<title>{describe(k)}</title>
			</rect>
			<text x={cx - 8} y={cy - 9} text-anchor="end" class="path-label">{k.separation === 1 ? '1, as fitted' : k.separation}</text>
		{/each}
		{#each others as k (k.key)}
			{@const cx = x(k.bunching2!.median)}
			{@const cy = y(pct(k))}
			{@const [dx, dy, anchor] = OFFSET[k.key] ?? [8, 15, 'start']}
			{#if k.key === 'eight_groups'}
				<line x1={cx + 4} y1={cy + 3} x2={cx + dx - 2} y2={cy + dy - 4} stroke={color(k)} stroke-width="0.8" />
			{/if}
			{#if k.key === 'eight_groups'}
				<polygon points="{cx},{cy - 6} {cx + 6},{cy + 5} {cx - 6},{cy + 5}" fill="#fff" stroke={color(k)} stroke-width="1.6" class="mark"
					><title>{describe(k)}</title></polygon
				>
			{:else if k.key === 'six_groups'}
				<polygon points="{cx},{cy - 6} {cx + 6},{cy} {cx},{cy + 6} {cx - 6},{cy}" fill="#fff" stroke={color(k)} stroke-width="1.6" class="mark"
					><title>{describe(k)}</title></polygon
				>
			{:else if k.key === 'three_scales'}
				<polygon points="{cx - 6},{cy - 5} {cx + 6},{cy - 5} {cx},{cy + 6}" fill="#fff" stroke={color(k)} stroke-width="1.6" class="mark"
					><title>{describe(k)}</title></polygon
				>
			{:else if k.key === 'gap_1_4'}
				<path d="M{cx - 2} {cy - 6}h4v4h4v4h-4v4h-4v-4h-4v-4h4z" fill="#fff" stroke={color(k)} stroke-width="1.4" class="mark"><title>{describe(k)}</title></path>
			{:else if k.key === 'two_bells'}
				<path d="M{cx - 2} {cy - 6}h4v4h4v4h-4v4h-4v-4h-4v-4h4z" fill={color(k)} class="mark"><title>{describe(k)}</title></path>
			{:else}
				<circle {cx} {cy} r="5.5" fill={k.key === 'blurred_copy' ? color(k) : '#fff'} stroke={color(k)} stroke-width="1.6" class="mark"
					><title>{describe(k)}</title></circle
				>
			{/if}
			<text x={cx + dx} y={cy + dy} text-anchor={anchor} class="kind-label" fill={color(k)}>{short(k)}</text>
		{/each}
	</svg>
	<details>
		<summary>The values as a table</summary>
		<table>
			<thead>
				<tr>
					<th scope="col">Kind</th><th scope="col">Pass all four (of 100)</th><th scope="col">95% interval</th><th scope="col">Bunching, two scales</th><th
						scope="col">At or above the real {Math.round(real)}</th
					>
				</tr>
			</thead>
			<tbody>
				{#each [...[...path].reverse(), ...others] as k (k.key)}
					<tr>
						<th scope="row">{k.label}</th>
						<td>{k.pass}</td>
						<td>{Math.round(100 * k.pass_interval[0])} to {Math.round(100 * k.pass_interval[1])}</td>
						<td>{Math.round(k.bunching2!.low)} to {Math.round(k.bunching2!.high)}</td>
						<td>{k.bunching2!.at_or_above} of {k.bunching2!.n}</td>
					</tr>
				{/each}
			</tbody>
		</table>
	</details>
	<figcaption>
		<span class="key"><svg viewBox="0 0 14 14" aria-hidden="true"><rect x="2" y="2" width="10" height="10" fill={WORLD.types} /></svg>Four groups,
			pulled toward each other; the number is the share of their fitted distance kept. Open square: 0.9, chosen because its
			bunching matches the real children's.</span
		>
		<span class="key"><svg viewBox="0 0 14 14" aria-hidden="true"><path d="M5 1h4v4h4v4h-4v4h-4v-4h-4v-4h4z" fill="#fff" stroke={WORLD.scales} stroke-width="1.3" /></svg
			>Open cross: two bells moved 40% further apart, chosen the same way.</span
		>
		<span class="key"><svg viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="5" fill="#fff" stroke={WORLD.scales} stroke-width="1.6" /></svg>Green:
			no groups.</span
		>
		Up: surveys passing all four replication tests. Each kind is 100 surveys for replication and 50 or 100 for bunching.
	</figcaption>
</figure>

<style>
	.separation {
		margin: 1.5rem 0;
		max-width: 46rem;
	}
	svg {
		width: 100%;
		height: auto;
		overflow: visible;
	}
	.grid {
		stroke: var(--rule);
		stroke-width: 0.6;
	}
	.tick {
		font-size: 11px;
		fill: var(--ink-2);
		font-variant-numeric: tabular-nums;
	}
	.axis {
		font-size: 12px;
		fill: var(--ink);
	}
	.real {
		stroke: var(--ink);
		stroke-width: 2.5;
	}
	.real-label {
		font-size: 12px;
		fill: var(--ink);
		font-weight: 600;
	}
	.whisker {
		stroke-width: 1;
		stroke-opacity: 0.45;
	}
	.path {
		fill: none;
		stroke: var(--types, #1e3a8a);
		stroke-width: 2;
	}
	.path-label,
	.kind-label {
		font-size: 11.5px;
	}
	.path-label {
		fill: var(--types, #1e3a8a);
	}
	/* On a phone the figure shrinks to about 60% of its drawn size; larger type keeps labels legible. */
	@media (max-width: 40rem) {
		.tick,
		.path-label,
		.kind-label {
			font-size: 17px;
		}
		.axis,
		.real-label {
			font-size: 18px;
		}
		.ytitle {
			display: none;
		}
	}
	figcaption {
		font-size: var(--step--1);
		color: var(--ink-2);
		margin-top: 0.5rem;
	}
	.key {
		display: inline-flex;
		align-items: baseline;
		gap: 0.35rem;
		margin-right: 1rem;
	}
	.key svg {
		width: 0.85rem;
		height: 0.85rem;
		flex: none;
	}
	details {
		margin-top: 0.75rem;
		font-size: var(--step--1);
	}
	table {
		border-collapse: collapse;
		margin-top: 0.5rem;
	}
	th,
	td {
		text-align: left;
		padding: 0.25rem 0.75rem 0.25rem 0;
		border-bottom: 1px solid var(--rule);
		font-variant-numeric: tabular-nums;
	}
</style>
