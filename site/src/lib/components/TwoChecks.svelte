<!--
	The story's summary figure: one row per kind of simulated survey, with its replication
	scores and its clumping scores side by side and the real children as a black line in each
	column. Replication rows all straddle the real line; clumping rows separate, so the reader
	sees which check can tell the kinds apart. A kind that was not run through a check says so
	in words. On a phone each row stacks its two strips.
-->
<script lang="ts">
	import { WORLD } from '#lib/groups.ts';

	export interface CheckKind {
		label: string;
		/** Types or scales: sets the mark's shape and color. */
		world: 'types' | 'scales';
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
</script>

<figure class="two">
	<div class="head" aria-hidden="true">
		<span></span>
		<span>Replication: lowest of the four tests<br /><small>0.3 to 1; dashed line is the pass mark</small></span>
		<span>Clumping score<br /><small>0 to 220; higher is more clumped</small></span>
	</div>
	<ul>
		{#each kinds as kind}
			{@const color = WORLD[kind.world]}
			<li class:out={kind.out}>
				<div class="name">
					<p class="label">{kind.label}</p>
					<p class="verdict">{kind.verdict}</p>
				</div>
				{#each [{ key: 'replication', values: kind.replication, x: xr, digits: 2, realValue: real.replication, title: 'Replication' }, { key: 'clumping', values: kind.clumping, x: xc, digits: 0, realValue: real.clumping, title: 'Clumping' }] as col}
					<div class="cell">
						<span class="phone-title">{col.title}</span>
						{#if col.values}
							<svg
								viewBox="0 0 {W} {H}"
								role="img"
								aria-label="{kind.label}, {col.title.toLowerCase()}: {range(col.values, col.digits)} across {col.values.length} surveys; real children {col.realValue.toFixed(col.digits)}"
							>
								{#if col.key === 'replication'}
									<rect x={PAD} y="1" width={col.x(passMark) - PAD} height={H - 2} class="fail" />
									<line x1={col.x(passMark)} x2={col.x(passMark)} y1="0" y2={H} class="pass" />
								{/if}
								{#each col.values as v, i}
									{#if kind.world === 'types'}
										<rect x={col.x(v) - 2.4} y={jitter(i) - 2.4} width="4.8" height="4.8" fill={color} fill-opacity="0.55" />
									{:else}
										<circle cx={col.x(v)} cy={jitter(i)} r="2.8" fill="none" stroke={color} stroke-opacity="0.8" stroke-width="1.1" />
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
	<figcaption>
		One mark per simulated survey; the black line is the real children (replication {real.replication.toFixed(2)}, clumping
		{Math.round(real.clumping)}). On replication every kind straddles the real line. On clumping the kinds separate.
	</figcaption>
</figure>

<style>
	.two {
		margin: 1.75rem 0;
		max-width: 62rem;
		font-size: var(--step--1);
	}
	.head,
	li {
		display: grid;
		grid-template-columns: 15rem minmax(0, 1fr) minmax(0, 1fr);
		gap: 0.25rem 1rem;
		align-items: center;
	}
	.head {
		color: var(--ink-2);
		padding-bottom: 0.35rem;
		border-bottom: 2px solid var(--ink);
		line-height: 1.3;
	}
	small {
		font-size: 0.85em;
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
	.none {
		color: var(--ink-2);
		font-style: italic;
	}
	.phone-title {
		display: none;
		color: var(--ink-2);
	}
	figcaption {
		margin-top: 0.6rem;
		color: var(--ink-2);
		max-width: 46rem;
	}
	@media (max-width: 44rem) {
		.head {
			display: none;
		}
		li {
			grid-template-columns: minmax(0, 1fr);
		}
		.phone-title {
			display: block;
		}
	}
</style>
