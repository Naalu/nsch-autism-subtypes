<!--
	The real children against the two made-up worlds, one row per measure on a shared scale.
	Slate-blue circles are sets made up from the two scales with no groups; amber squares are
	sets made up from four separate types; the ink bar is the real children. An optional pass
	line marks the score a check had to reach. When the chart scrolls into view the made-up
	marks slide out from the real value to their own, so the eye starts on the real children.
-->
<script lang="ts">
	import type { CheckRow } from '#lib/evidence.ts';
	import { WORLD } from '#lib/groups.ts';
	import { inview } from '#lib/inview.ts';

	interface Props {
		rows: CheckRow[];
		domain?: [number, number];
		ticks?: number[];
		log?: boolean;
		format?: (v: number) => string;
		tickFormat?: (v: number) => string;
		/** What the scale measures, shown under the chart. */
		note?: string;
		legend?: boolean;
		/** Show the made-up sets; false draws the real children only. */
		simulated?: boolean;
		/** A score the check had to reach, drawn as a dashed line with this label. */
		passLine?: { value: number; label: string };
		/** A short reading printed under a row's label, keyed by the row's key. */
		notes?: Record<string, string>;
		/** Shade the full range of each simulated kind behind its marks. */
		bands?: boolean;
	}
	let {
		rows,
		domain = [0.4, 1.0],
		ticks = [0.4, 0.6, 0.8, 1.0],
		log = false,
		format = (v: number) => v.toFixed(2),
		tickFormat = (v: number) => v.toFixed(1),
		note = 'Agreement between two sortings of the same children: 0 is no better than chance, 1 is identical.',
		legend = true,
		simulated = true,
		passLine,
		notes = {},
		bands = true
	}: Props = $props();

	const W = 420;
	const H = 50;
	const PAD = 10;
	const t = (v: number) => (log ? Math.log10(v) : v);
	const x = (v: number) => PAD + ((t(v) - t(domain[0])) / (t(domain[1]) - t(domain[0]))) * (W - 2 * PAD);
	const fmt = (v: number) => format(v);
	const nearEnd = (v: number) => x(v) > W * 0.85;
	const sets = $derived(rows[0]?.noGroups.length ?? 0);
	/** With many sets the marks shrink and fade, and a band behind them carries the range. */
	const dense = $derived(sets > 8);
	const span = (xs: number[]) => ({ from: x(Math.min(...xs)), width: Math.max(x(Math.max(...xs)) - x(Math.min(...xs)), 1) });
</script>

<figure class="strip" use:inview>
	{#if legend}
		<ul class="legend">
			<li><svg viewBox="0 0 14 14" aria-hidden="true"><rect x="5.5" y="0" width="3" height="14" class="real" /></svg>The real children</li>
			{#if simulated}
				<li>
					<svg viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="4.5" fill={WORLD.scales} /></svg>Simulated, no groups ({sets} sets)
				</li>
				<li>
					<svg viewBox="0 0 14 14" aria-hidden="true"><rect x="3" y="3" width="8" height="8" fill={WORLD.types} /></svg>Simulated, four groups ({sets} sets)
				</li>
			{/if}
			{#if passLine}
				<li><svg viewBox="0 0 14 14" aria-hidden="true"><line x1="7" x2="7" y1="0" y2="14" class="pass" /></svg>{passLine.label}</li>
			{/if}
		</ul>
	{/if}

	<div class="axis-row">
		<span></span>
		<svg viewBox="0 0 {W} 18" aria-hidden="true">
			{#each ticks as tick}
				<text x={x(tick)} y="12" text-anchor="middle" class="tick">{tickFormat(tick)}</text>
			{/each}
		</svg>
	</div>

	{#each rows as row}
		<div class="row">
			<p class="label">
				{row.label}
				{#if notes[row.key]}<span class="row-note">{notes[row.key]}</span>{/if}
			</p>
			<svg
				viewBox="0 0 {W} {H}"
				role="img"
				aria-label={simulated
					? `${row.label}: real children ${fmt(row.real)}; no groups ${fmt(Math.min(...row.noGroups))} to ${fmt(Math.max(...row.noGroups))}; four separate types ${fmt(Math.min(...row.fourGroups))} to ${fmt(Math.max(...row.fourGroups))}`
					: `${row.label}: ${fmt(row.real)}`}
			>
				{#each ticks as tick}
					<line x1={x(tick)} x2={x(tick)} y1="2" y2={H - 2} class="grid" />
				{/each}
				{#if passLine}
					<line x1={x(passLine.value)} x2={x(passLine.value)} y1="2" y2={H - 2} class="pass" />
				{/if}
				{#if simulated && bands}
					<rect x={span(row.noGroups).from} y="20" width={span(row.noGroups).width} height="12" rx="2" fill={WORLD.scales} fill-opacity="0.16" class="band" />
					<rect x={span(row.fourGroups).from} y="33" width={span(row.fourGroups).width} height="11" rx="2" fill={WORLD.types} fill-opacity="0.2" class="band" />
				{/if}
				{#if simulated}
					{#each row.noGroups as v, i}
						<circle
							cx={x(row.real)}
							cy="26"
							r={dense ? 3 : 4.5}
							fill={WORLD.scales}
							fill-opacity={dense ? 0.55 : 0.8}
							class="mark"
							style:--dx="{x(v) - x(row.real)}px"
							style:--delay="{i * 12}ms"><title>No groups: {fmt(v)}</title></circle
						>
					{/each}
					{#each row.fourGroups as v, i}
						<rect
							x={x(row.real) - (dense ? 2.5 : 3.5)}
							y={dense ? 36 : 35}
							width={dense ? 5 : 7}
							height={dense ? 5 : 7}
							fill={WORLD.types}
							fill-opacity={dense ? 0.6 : 0.85}
							class="mark"
							style:--dx="{x(v) - x(row.real)}px"
							style:--delay="{150 + i * 12}ms"><title>Four separate types: {fmt(v)}</title></rect
						>
					{/each}
				{/if}
				<rect x={x(row.real) - 1.5} y="14" width="3" height={H - 16} class="real"><title>Real children: {fmt(row.real)}</title></rect>
				<text x={x(row.real)} y="10" text-anchor={nearEnd(row.real) ? 'end' : 'middle'} class="value">{fmt(row.real)}</text>
			</svg>
		</div>
	{/each}
	<p class="scale-note">{note}</p>

	<details>
		<summary>The values as a table</summary>
		<table>
			<thead>
				<tr>
					<th scope="col">Measure</th><th scope="col">Real</th>
					{#if simulated}<th scope="col">No groups</th><th scope="col">Four separate types</th>{/if}
				</tr>
			</thead>
			<tbody>
				{#each rows as row}
					<tr>
						<th scope="row">{row.label}</th>
						<td class="num">{fmt(row.real)}</td>
						{#if simulated}
							<td class="num">{fmt(Math.min(...row.noGroups))} to {fmt(Math.max(...row.noGroups))}</td>
							<td class="num">{fmt(Math.min(...row.fourGroups))} to {fmt(Math.max(...row.fourGroups))}</td>
						{/if}
					</tr>
				{/each}
			</tbody>
		</table>
	</details>
</figure>

<style>
	.strip {
		margin: 1.25rem 0 1.5rem;
		max-width: 52rem;
		font-size: var(--step--1);
	}
	.legend {
		list-style: none;
		padding: 0;
		margin: 0 0 0.75rem;
		display: flex;
		flex-wrap: wrap;
		gap: 0.3rem 1.5rem;
	}
	.legend li {
		display: flex;
		align-items: center;
		gap: 0.4rem;
	}
	.legend svg {
		width: 14px;
		height: 14px;
		flex: none;
	}
	.axis-row,
	.row {
		display: grid;
		grid-template-columns: 15rem minmax(0, 1fr);
		gap: 1rem;
		align-items: center;
	}
	@media (max-width: 40rem) {
		.axis-row,
		.row {
			grid-template-columns: minmax(0, 1fr);
			gap: 0.1rem;
		}
		.axis-row span {
			display: none;
		}
		.row {
			margin-top: 0.6rem;
		}
	}
	.label {
		margin: 0;
		line-height: 1.3;
	}
	svg {
		display: block;
		width: 100%;
		height: auto;
		overflow: visible;
	}
	.grid {
		stroke: var(--rule);
	}
	.pass {
		stroke: var(--ink);
		stroke-width: 1.5;
		stroke-dasharray: 4 3;
	}
	.tick {
		font-size: 13px;
		fill: var(--ink-2);
		font-family: var(--font);
	}
	.real {
		fill: var(--ink);
	}
	/* Made-up marks start on the real value and slide to their own when the chart is in view. */
	.mark {
		transform: translateX(var(--dx));
		transition:
			transform 700ms cubic-bezier(0.2, 0.7, 0.2, 1) var(--delay),
			opacity 200ms linear var(--delay);
	}
	.strip:global(.armed:not(.inview)) .mark {
		transform: translateX(0);
		opacity: 0;
	}
	.value {
		paint-order: stroke;
		stroke: #fff;
		stroke-width: 4px;
		stroke-linejoin: round;
		font-size: 12px;
		font-weight: 600;
		fill: var(--ink);
		font-family: var(--font);
	}
	.scale-note {
		color: var(--ink-2);
		margin-top: 0.6rem;
	}
	details {
		margin-top: 0.5rem;
	}
	summary {
		cursor: pointer;
		color: var(--ink-2);
	}
	table {
		border-collapse: collapse;
		margin-top: 0.5rem;
	}
	th,
	td {
		text-align: left;
		padding: 0.15rem 0.75rem 0.15rem 0;
		font-weight: 400;
		vertical-align: top;
	}
	thead th {
		font-weight: 600;
	}
	.row-note {
		display: block;
		margin-top: 0.15rem;
		font-size: 0.86em;
		color: var(--ink-2);
	}
	.band {
		transition: opacity 400ms 500ms;
	}
	.strip:global(.armed:not(.inview)) .band {
		opacity: 0;
	}
	@media (prefers-reduced-motion: reduce) {
		.band {
			transition: none;
		}
	}
</style>
