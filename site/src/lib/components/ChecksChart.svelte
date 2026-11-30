<!--
	The story's central chart. One row per replication check on a shared scale of agreement:
	the real children as an ink bar, every simulated set with no types as an open circle,
	every set built from four types as a filled square. The reader can move the pass mark;
	the tallies above the chart and beside each row are recounted as it moves, so the reader
	sees for themselves that the usual mark passes most children with no types and that a
	mark strict enough to fail them fails the real children too.
-->
<script lang="ts">
	import type { CheckRow } from '#lib/evidence.ts';
	import { WORLD } from '#lib/groups.ts';
	import { inview } from '#lib/inview.ts';

	interface Props {
		rows: CheckRow[];
		/** For each simulated set, its lowest score across the rows: the set passes every check when this reaches the mark. */
		lowest: { none: number[]; types: number[]; eight?: number[] };
		/** The pass mark fixed before any model was fit. */
		fixed: number;
	}
	let { rows, lowest, fixed }: Props = $props();

	const id = $props.id();
	const DOMAIN: [number, number] = [0.3, 1.0];
	const TICKS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0];
	const W = 520;
	const H = $derived(rows[0]?.eight ? 72 : 52);
	const PAD = 12;
	const x = (v: number) => PAD + ((v - DOMAIN[0]) / (DOMAIN[1] - DOMAIN[0])) * (W - 2 * PAD);

	let chosen = $state<number | null>(null);
	const mark = $derived(chosen ?? fixed);
	const moved = $derived(Math.abs(mark - fixed) > 1e-9);

	const passing = (values: number[]) => values.filter((v) => v >= mark).length;
	const sets = $derived(lowest.none.length);
	const realPasses = $derived(rows.filter((r) => r.real >= mark).length);
	const two = (v: number) => v.toFixed(2);
	const lowestReal = $derived(Math.min(...rows.map((r) => r.real)));
	const lanes = (row: CheckRow) =>
		[
			{ label: 'Scales', values: row.noGroups },
			{ label: 'Four types', values: row.fourGroups },
			...(row.eight ? [{ label: 'Eight types', values: row.eight }] : [])
		].map((l) => ({ ...l, pass: passing(l.values) }));
</script>

<figure class="checks" use:inview>
	<div class="tally" aria-live="polite" style:--cols={lowest.eight ? 4 : 3}>
		<p><span class="big">{realPasses} of {rows.length}</span> tests passed by the <strong>real children</strong></p>
		<p>
			<span class="big">{passing(lowest.none)} of {sets}</span> surveys with <strong>scales</strong> pass all {rows.length}
		</p>
		<p>
			<span class="big">{passing(lowest.types)} of {sets}</span> surveys with <strong>four types like ours</strong> pass all {rows.length}
		</p>
		{#if lowest.eight}
			<p>
				<span class="big">{passing(lowest.eight)} of {lowest.eight.length}</span> surveys with <strong>eight overlapping types</strong> pass all
				{rows.length}
			</p>
		{/if}
	</div>

	<div class="control">
		<label for="{id}-mark">Pass mark: <output>{two(mark)}</output></label>
		<input id="{id}-mark" type="range" min="0.5" max="0.9" step="0.01" value={mark} oninput={(e) => (chosen = Number(e.currentTarget.value))} />
		<span class="stops">
			<button type="button" onclick={() => (chosen = null)} aria-pressed={!moved}>Our mark, {two(fixed)}</button>
			<button type="button" onclick={() => (chosen = Math.ceil(lowestReal * 1000 + 0.5) / 1000)} aria-pressed={Math.abs(mark - Math.ceil(lowestReal * 1000 + 0.5) / 1000) < 1e-9}
				>Just above our lowest score</button
			>
		</span>
		<span class="nudge">Our mark was fixed before any model was fit. Slide it, or jump to a stop, to see who would pass at another.</span>
	</div>

	<ul class="legend">
		<li><svg viewBox="0 0 14 14" aria-hidden="true"><rect x="5.5" y="0" width="3" height="14" fill="var(--ink)" /></svg>The real children</li>
		<li>
			<svg viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="4" fill="none" stroke={WORLD.scales} stroke-width="1.6" /></svg>One
			survey with scales
		</li>
		<li><svg viewBox="0 0 14 14" aria-hidden="true"><rect x="3" y="3" width="8" height="8" fill={WORLD.types} /></svg>One survey with four types like ours</li>
		{#if lowest.eight}
			<li>
				<svg viewBox="0 0 14 14" aria-hidden="true"><polygon points="7,2 12,11 2,11" fill="none" stroke={WORLD.types} stroke-width="1.4" /></svg>One survey
				with eight overlapping types
			</li>
		{/if}
		<li><svg viewBox="0 0 14 14" aria-hidden="true"><line x1="7" x2="7" y1="0" y2="14" class="pass" /></svg>Pass mark</li>
	</ul>

	<div class="axis-row">
		<span class="axis-title">Agreement between two sortings (0 chance, 1 identical)</span>
		<svg viewBox="0 0 {W} 18" aria-hidden="true">
			{#each TICKS as tick}
				<text x={x(tick)} y="12" text-anchor="middle" class="tick">{tick.toFixed(1)}</text>
			{/each}
		</svg>
	</div>

	{#each rows as row}
		{@const none = passing(row.noGroups)}
		{@const types = passing(row.fourGroups)}
		{@const beats = row.noGroups.filter((v) => v < row.real).length}
		<div class="row">
			<div class="label">
				<p>{row.label}</p>
				<p class="counts">
					Real children: <strong>{two(row.real)}, {row.real >= mark ? 'pass' : 'fail'}</strong>. Scales: {none} of {row.noGroups.length} surveys
					pass. Four types: {types} of {row.fourGroups.length}.{#if row.eight}&nbsp;Eight types: {passing(row.eight)} of {row.eight.length}.{/if}
				</p>
			</div>
			<svg
				viewBox="0 0 {W} {H}"
				role="img"
				aria-label="{row.label}: real children {two(row.real)}, higher than {beats} of the {row.noGroups.length} surveys with scales; surveys with scales {two(Math.min(...row.noGroups))} to {two(Math.max(...row.noGroups))}; surveys with four types {two(Math.min(...row.fourGroups))} to {two(Math.max(...row.fourGroups))}"
			>
				<rect x={PAD} y="2" width={Math.max(x(mark) - PAD, 0)} height={H - 4} class="failzone" />
				{#each TICKS as tick}
					<line x1={x(tick)} x2={x(tick)} y1="2" y2={H - 2} class="grid" />
				{/each}
				{#each row.noGroups as v, i}
					<circle
						cx={x(row.real)}
						cy={18 + (((i * 7) % 5) - 2) * 2}
						r="3.2"
						fill="#fff"
						fill-opacity="0.6"
						stroke={WORLD.scales}
						stroke-width="1.1"
						stroke-opacity={v >= mark ? 0.9 : 0.4}
						class="mark"
						style:--dx="{x(v) - x(row.real)}px"
						style:--delay="{i * 8}ms"
					/>
				{/each}
				{#each row.fourGroups as v, i}
					<rect
						x={x(row.real) - 2.6}
						y={36 + (((i * 3) % 4) - 1.5) * 2}
						width="5.2"
						height="5.2"
						fill={WORLD.types}
						fill-opacity={v >= mark ? 0.7 : 0.3}
						class="mark"
						style:--dx="{x(v) - x(row.real)}px"
						style:--delay="{400 + i * 8}ms"
					/>
				{/each}
				{#each row.eight ?? [] as v, i}
					{@const y = 58 + (((i * 3) % 4) - 1.5) * 2}
					<polygon
						points="{x(row.real)},{y - 3} {x(row.real) + 3},{y + 2.5} {x(row.real) - 3},{y + 2.5}"
						fill="none"
						stroke={WORLD.types}
						stroke-width="1"
						stroke-opacity={v >= mark ? 0.9 : 0.35}
						class="mark"
						style:--dx="{x(v) - x(row.real)}px"
						style:--delay="{800 + i * 8}ms"
					/>
				{/each}
				<line x1={x(mark)} x2={x(mark)} y1="0" y2={H} class="pass" />
				<rect x={x(row.real) - 1.75} y="12" width="3.5" height={H - 14} fill="var(--ink)" />
				<text x={x(row.real)} y="9" text-anchor="middle" class="value">{two(row.real)}</text>
			</svg>
			<ul class="phone-bars" aria-hidden="true">
				{#each lanes(row) as lane}
					<li>
						<span>{lane.label}</span>
						<span class="bar"><span style:width="{lane.pass}%"></span></span>
						<span class="n">{lane.pass} pass</span>
					</li>
				{/each}
			</ul>
		</div>
	{/each}
	<p class="caption">
		Each row is one test: sort the same children with two models and score how alike the two sortings are. Everything in the
		shaded stretch, left of the pass mark, fails. The axis starts at 0.3.
	</p>

	<details>
		<summary>The values as a table</summary>
		<table>
			<thead>
				<tr>
					<th scope="col">Check</th><th scope="col">Real</th><th scope="col">Scales</th><th scope="col">Four types</th>{#if lowest.eight}<th scope="col"
							>Eight types</th
						>{/if}
				</tr>
			</thead>
			<tbody>
				{#each rows as row}
					<tr>
						<th scope="row">{row.label}</th>
						<td>{two(row.real)}</td>
						<td>{two(Math.min(...row.noGroups))} to {two(Math.max(...row.noGroups))}</td>
						<td>{two(Math.min(...row.fourGroups))} to {two(Math.max(...row.fourGroups))}</td>
						{#if row.eight}<td>{two(Math.min(...row.eight))} to {two(Math.max(...row.eight))}</td>{/if}
					</tr>
				{/each}
			</tbody>
		</table>
	</details>
</figure>

<style>
	.checks {
		margin: 1.5rem 0;
		max-width: 60rem;
		font-size: var(--step--1);
	}
	.tally {
		display: grid;
		grid-template-columns: repeat(var(--cols, 3), minmax(0, 1fr));
		gap: 1rem;
		margin-bottom: 1rem;
	}
	.tally p {
		margin: 0;
		padding: 0.75rem 0 0;
		border-top: 3px solid var(--ink);
		line-height: 1.35;
	}
	.big {
		display: block;
		font-family: var(--serif);
		font-size: var(--step-2);
		line-height: 1.1;
		font-variant-numeric: tabular-nums;
	}
	.control {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem 1rem;
		padding: 0.75rem 1rem;
		background: #fff;
		border: 1px solid var(--rule);
		margin-bottom: 0.9rem;
	}
	.control label {
		font-weight: 600;
		font-variant-numeric: tabular-nums;
	}
	.control input {
		flex: 1 1 14rem;
		max-width: 22rem;
		accent-color: var(--ink);
		min-height: 1.75rem;
	}
	.control button {
		font: inherit;
		background: #fff;
		border: 1px solid var(--ink);
		border-radius: 4px;
		padding: 0.2rem 0.7rem;
		cursor: pointer;
	}
	.nudge {
		color: var(--ink-2);
	}
	.legend {
		list-style: none;
		padding: 0;
		margin: 0 0 0.5rem;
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
		grid-template-columns: 17rem minmax(0, 1fr);
		gap: 1rem;
		align-items: center;
	}
	.row {
		border-top: 1px solid var(--rule);
		padding-block: 0.35rem;
	}
	.axis-title {
		color: var(--ink-2);
		align-self: end;
	}
	.label p {
		margin: 0;
		line-height: 1.3;
	}
	.label .counts {
		margin-top: 0.2rem;
		font-size: 0.9em;
		color: var(--ink-2);
		font-variant-numeric: tabular-nums;
	}
	.counts strong {
		color: var(--ink);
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
	.failzone {
		fill: #1c2230;
		fill-opacity: 0.05;
	}
	.pass {
		stroke: var(--ink);
		stroke-width: 1.5;
		stroke-dasharray: 4 3;
	}
	.tick {
		font-size: 12px;
		fill: var(--ink-2);
		font-family: var(--font);
	}
	.value {
		paint-order: stroke;
		stroke: var(--paper, #fff);
		stroke-width: 4px;
		stroke-linejoin: round;
		font-size: 12px;
		font-weight: 600;
		fill: var(--ink);
		font-family: var(--font);
	}
	/* Simulated marks start on the real value and slide to their own when the chart comes into view. */
	.mark {
		transform: translateX(var(--dx));
		transition:
			transform 800ms cubic-bezier(0.2, 0.7, 0.2, 1) var(--delay),
			opacity 200ms linear var(--delay);
	}
	.checks:global(.armed:not(.inview)) .mark {
		transform: translateX(0);
		opacity: 0;
	}
	.caption {
		color: var(--ink-2);
		margin-top: 0.6rem;
		max-width: 46rem;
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
	@media (max-width: 44rem) {
		.tally {
			grid-template-columns: minmax(0, 1fr);
			gap: 0.5rem;
		}
		.big {
			display: inline;
			font-size: var(--step-1);
			margin-right: 0.3rem;
		}
		.axis-row,
		.row {
			grid-template-columns: minmax(0, 1fr);
			gap: 0.2rem;
		}
		.axis-title {
			display: none;
		}
	}
	@media (max-width: 44rem) {
		.tick,
		.value {
			font-size: 19px;
		}
	}
	.stops {
		display: flex;
		flex-wrap: wrap;
		gap: 0.4rem;
	}
	.stops button[aria-pressed='true'] {
		background: var(--ink);
		color: #fff;
	}
	.phone-bars {
		display: none;
		list-style: none;
		margin: 0.3rem 0 0;
		padding: 0;
		font-variant-numeric: tabular-nums;
	}
	.phone-bars li {
		display: grid;
		grid-template-columns: 6.5rem minmax(0, 1fr) 4rem;
		gap: 0.5rem;
		align-items: center;
	}
	.phone-bars .bar {
		height: 0.6rem;
		background: var(--rule);
	}
	.phone-bars .bar span {
		display: block;
		height: 100%;
		background: var(--ink);
	}
	@media (max-width: 44rem) {
		.row svg,
		.legend,
		.axis-row,
		.label .counts {
			display: none;
		}
		.phone-bars {
			display: block;
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.mark {
			transition: none;
		}
	}
</style>
