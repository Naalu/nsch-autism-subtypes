<!--
	The story's summary figure: one row per kind of simulated survey, sorted from most to least
	clumped, with its replication scores and its clumping scores side by side and the real
	children as a labeled black line in each column. Replication rows all straddle the real line;
	clumping rows separate, so the reader sees which check can tell the kinds apart. A kind that
	was not run through a check says so in words. Each kind keeps one marker shape everywhere on
	the page. On a phone the two columns stay side by side under each row's name.
-->
<script lang="ts">
	import { WORLD } from '#lib/groups.ts';

	export type Marker = 'square' | 'triangle' | 'diamond' | 'circle' | 'dot' | 'plus';
	export interface CheckKind {
		label: string;
		/** Types or scales: sets the mark's color. */
		world: 'types' | 'scales';
		marker: Marker;
		/** Each survey's lowest score across the four replication tests, or null if not run. */
		replication: number[] | null;
		/** Each survey's clumping score, or null if not run. */
		clumping: number[] | null;
		/** One short verdict, in words. */
		verdict: string;
		/** Whether the checks rule this kind out. */
		out: boolean;
	}

	interface Props {
		kinds: CheckKind[];
		real: { replication: number; clumping: number };
		passMark: number;
	}
	let { kinds, real, passMark }: Props = $props();

	const W = 300;
	const H = 30;
	const PAD = 8;
	const REP: [number, number] = [0.3, 1];
	const CLUMP: [number, number] = [0, 220];
	const scale = (d: [number, number]) => (v: number) => PAD + ((Math.min(Math.max(v, d[0]), d[1]) - d[0]) / (d[1] - d[0])) * (W - 2 * PAD);
	const xr = scale(REP);
	const xc = scale(CLUMP);
	const range = (v: number[], digits: number) => `${Math.min(...v).toFixed(digits)} to ${Math.max(...v).toFixed(digits)}`;
	const jitter = (i: number) => H / 2 + (((i * 7) % 5) - 2) * 2.6;
	const median = (v: number[] | null) => (v && v.length ? [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)] : -Infinity);
	const sorted = $derived([...kinds].sort((a, b) => median(b.clumping) - median(a.clumping)));
	/** How many of a kind's surveys reach the real children's clumping score. */
	const reach = (v: number[]) => v.filter((x) => x >= real.clumping).length;

	const columns = $derived([
		{ key: 'replication' as const, title: 'Replication: lowest of the four tests', short: 'Replication', x: xr, digits: 2, realValue: real.replication, ticks: [0.4, 0.6, 0.8] },
		{ key: 'clumping' as const, title: 'Clumping score (higher: more bunched)', short: 'Clumping', x: xc, digits: 0, realValue: real.clumping, ticks: [0, 50, 100, 150, 200] }
	]);
</script>

<figure class="two">
	<div class="grid head">
		<span class="corner">Kind of simulated survey</span>
		{#each columns as col}
			<div class="axis">
				<span class="col-title">{col.title}</span>
				<svg viewBox="0 0 {W} 30" aria-hidden="true">
					{#each col.ticks as t}
						<text x={col.x(t)} y="26" text-anchor="middle" class="tick">{col.digits ? t.toFixed(1) : t}</text>
					{/each}
					<text x={col.x(col.realValue)} y="11" text-anchor="middle" class="real-label">Real children {col.realValue.toFixed(col.digits)}</text>
				</svg>
			</div>
		{/each}
	</div>
	<ul>
		{#each sorted as kind}
			{@const color = WORLD[kind.world]}
			<li class="grid" class:out={kind.out}>
				<div class="name">
					<p class="label">{kind.label}</p>
					<p class="verdict">{kind.verdict}</p>
					{#if kind.clumping}<p class="reach">{reach(kind.clumping)} of {kind.clumping.length} at or above the real clumping score</p>{/if}
				</div>
				{#each columns as col}
					{@const values = kind[col.key]}
					<div class="cell">
						<span class="cell-title">{col.short}, real {col.realValue.toFixed(col.digits)}{#if values && col.key === 'clumping'}: {reach(values)} of {values.length} at or above{/if}</span>
						{#if values}
							<svg
								viewBox="0 0 {W} {H}"
								role="img"
								aria-label="{kind.label}, {col.key}: {range(values, col.digits)} across {values.length} surveys; real children {col.realValue.toFixed(col.digits)}"
							>
								{#each col.ticks as t}<line x1={col.x(t)} x2={col.x(t)} y1="0" y2={H} class="grid-line" />{/each}
								{#if col.key === 'replication'}
									<rect x={PAD} y="1" width={col.x(passMark) - PAD} height={H - 2} class="fail" />
									<line x1={col.x(passMark)} x2={col.x(passMark)} y1="0" y2={H} class="pass" />
								{/if}
								{#each values as v, i}
									{@const cx = col.x(v)}
									{@const cy = jitter(i)}
									{#if kind.marker === 'square'}
										<rect x={cx - 2.4} y={cy - 2.4} width="4.8" height="4.8" fill={color} fill-opacity="0.55" />
									{:else if kind.marker === 'triangle'}
										<polygon points="{cx},{cy - 3} {cx + 3},{cy + 2.5} {cx - 3},{cy + 2.5}" fill="none" stroke={color} stroke-width="1" />
									{:else if kind.marker === 'diamond'}
										<polygon points="{cx},{cy - 3.2} {cx + 3.2},{cy} {cx},{cy + 3.2} {cx - 3.2},{cy}" fill="none" stroke={color} stroke-width="1" />
									{:else if kind.marker === 'plus'}
										<path d="M{cx - 3},{cy}h6M{cx},{cy - 3}v6" stroke={color} stroke-width="1.2" />
									{:else if kind.marker === 'dot'}
										<circle {cx} {cy} r="2.6" fill={color} fill-opacity="0.6" />
									{:else}
										<circle {cx} {cy} r="2.8" fill="none" stroke={color} stroke-opacity="0.8" stroke-width="1.1" />
									{/if}
								{/each}
								<line x1={col.x(col.realValue)} x2={col.x(col.realValue)} y1="0" y2={H} class="real" />
							</svg>
						{:else}
							<p class="none">Not run</p>
						{/if}
					</div>
				{/each}
			</li>
		{/each}
	</ul>
	<ul class="key">
		<li><svg viewBox="0 0 14 14" aria-hidden="true"><line x1="7" x2="7" y1="0" y2="14" class="real" /></svg>Real children</li>
		<li><svg viewBox="0 0 14 14" aria-hidden="true"><line x1="7" x2="7" y1="0" y2="14" class="pass" /></svg>Pass mark, {passMark}</li>
		<li><span class="swatch" style:background={WORLD.types}></span>Types</li>
		<li><span class="swatch" style:background={WORLD.scales}></span>Scales (no types)</li>
	</ul>
	<figcaption>
		One mark per simulated survey, in the shape that kind has on every chart on this page. On replication every kind overlaps the
		real line, so pass rates cannot tell them apart. On clumping the kinds separate.
	</figcaption>
</figure>

<style>
	.two {
		margin: 1.75rem 0;
		max-width: 62rem;
		font-size: var(--step--1);
	}
	.grid {
		display: grid;
		grid-template-columns: 14rem minmax(0, 1fr) minmax(0, 1fr);
		gap: 0.25rem 1rem;
		align-items: center;
	}
	.head {
		align-items: end;
		padding-bottom: 0.2rem;
		border-bottom: 2px solid var(--ink);
	}
	.corner,
	.col-title {
		color: var(--ink-2);
		line-height: 1.3;
	}
	.col-title {
		display: block;
	}
	ul {
		list-style: none;
		margin: 0;
		padding: 0;
	}
	li {
		padding: 0.45rem 0;
		border-bottom: 1px solid var(--rule);
	}
	p {
		margin: 0;
	}
	.label {
		font-weight: 600;
		line-height: 1.3;
	}
	.verdict {
		color: var(--ink-2);
		line-height: 1.3;
	}
	.out .label {
		color: var(--ink-2);
	}
	.out .verdict {
		font-weight: 600;
		color: var(--ink);
	}
	svg {
		display: block;
		width: 100%;
		height: auto;
		overflow: visible;
	}
	.tick {
		font-size: 12px;
		fill: var(--ink-2);
		font-family: var(--font);
	}
	.real-label {
		font-size: 12px;
		font-weight: 600;
		fill: var(--ink);
		font-family: var(--font);
	}
	.grid-line {
		stroke: var(--rule);
	}
	.fail {
		fill: #1c2230;
		fill-opacity: 0.05;
	}
	.pass {
		stroke: var(--ink);
		stroke-width: 1;
		stroke-dasharray: 3 3;
	}
	.real {
		stroke: var(--ink);
		stroke-width: 2.5;
	}
	.reach {
		color: var(--ink-2);
		font-size: 0.92em;
		line-height: 1.3;
	}
	.cell-title {
		display: none;
	}
	.key {
		display: flex;
		flex-wrap: wrap;
		gap: 0.3rem 1.2rem;
		margin-top: 0.6rem;
		color: var(--ink-2);
	}
	.key li {
		display: flex;
		align-items: center;
		gap: 0.4rem;
		border: 0;
		padding: 0;
	}
	.key svg {
		width: 14px;
		height: 14px;
	}
	.swatch {
		display: inline-block;
		width: 12px;
		height: 12px;
		border-radius: 2px;
	}
	.none {
		color: var(--ink-2);
		font-style: italic;
	}
	figcaption {
		margin-top: 0.6rem;
		color: var(--ink-2);
		max-width: 46rem;
	}
	@media (max-width: 44rem) {
		.grid {
			grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
			gap: 0.2rem 0.6rem;
		}
		.corner {
			display: none;
		}
		.name {
			grid-column: 1 / -1;
		}
		.reach {
			display: none;
		}
		.cell-title {
			display: block;
			color: var(--ink-2);
			font-size: 0.85em;
			line-height: 1.25;
		}
		.tick {
			font-size: 20px;
		}
		.real-label {
			display: none;
		}
	}
</style>
