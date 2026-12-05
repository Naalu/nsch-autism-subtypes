<!--
	Step 3's picture and scorecard in one: a row for each kind of simulated survey, a strip on each
	bunching measure with one mark per survey and the real children as a black line, the verdict
	under each strip from the shared match rule (`verdictOf`), and the kind's replication count.
	Groups are navy squares, no groups green circles, as in every other chart. Every number comes
	from simulations.json "matched".
-->
<script lang="ts">
	import type { Bunching, Matched, MatchedKind } from '#lib/data.ts';
	import { kindOf, verdictOf } from '#lib/evidence.ts';
	import { WORLD } from '#lib/groups.ts';

	interface Props {
		matched: Matched;
		/** Kinds to show, top to bottom, each with the name printed on its row. */
		rows: { key: string; name: string; note?: string }[];
		/** The kind whose two-scale match was chosen, marked "by construction". */
		/** Kinds whose setting was chosen to match, and the measures on which that match is built in. */
		construction?: Record<string, string[]>;
	}
	let { matched, rows, construction = { sep_0_9: ['bunching2'] } }: Props = $props();

	const W = 240;
	const H = 30;
	const PAD = 8;
	const MEASURES = [
		{ key: 'bunching2', name: 'Bunching, two scales', short: 'Two scales', max: 215, ticks: [0, 100, 200] },
		{ key: 'bunching4', name: 'Bunching, four scales', short: 'Four scales', max: 430, ticks: [0, 200, 400] }
	] as const;
	type MeasureKey = (typeof MEASURES)[number]['key'];
	const x = (v: number, max: number) => PAD + (Math.min(v, max) / max) * (W - 2 * PAD);
	const real = $derived({ bunching2: matched.real.bunching2, bunching4: matched.real.bunching4 });
	const realText = { bunching2: (v: number) => Math.round(v).toString(), bunching4: (v: number) => v.toFixed(1) };
	const shown = $derived(rows.map((r) => ({ ...r, kind: kindOf(matched, r.key) })));
	const color = (k: MatchedKind) => (k.family === 'groups' ? WORLD.types : WORLD.scales);
	const words = (b: Bunching) => `${b.at_or_above} of ${b.n} at or above`;
	const describe = (k: MatchedKind, name: string, measure: string, b: Bunching | null, realValue: number) =>
		b
			? `${name}, ${measure}: surveys score ${Math.round(b.low)} to ${Math.round(b.high)}, real children ${Math.round(realValue)}; ${words(b)}; ${verdictOf(b)}`
			: `${name}, ${measure}: not run`;
</script>

<figure class="strips">
	<table>
		<caption>
			Where the real children fall among simulated surveys of each kind. A kind <strong>matches</strong> a measure when at least one
			survey in ten scores on each side of the real children.
		</caption>
		<thead>
			<tr>
				<th scope="col" class="kind-col">Simulated surveys</th>
				{#each MEASURES as m}
					<th scope="col">{m.name}</th>
				{/each}
				<th scope="col" class="pass-col">Replication: pass all four tests</th>
			</tr>
			<tr class="axis" aria-hidden="true">
				<td class="kind-col"></td>
				{#each MEASURES as m}
					<td>
						<span class="phone-name">{m.short}</span>
						<svg viewBox="0 0 {W} 30">
							{#each m.ticks as t}
								<text x={x(t, m.max)} y="11" text-anchor={t === 0 ? 'start' : t === m.ticks[m.ticks.length - 1] ? 'end' : 'middle'} class="tick">{t}</text>
							{/each}
							<text
								x={x(real[m.key as MeasureKey], m.max)}
								y="26"
								text-anchor="middle"
								class="real-label">Real children {realText[m.key as MeasureKey](real[m.key as MeasureKey])}</text
							>
						</svg>
					</td>
				{/each}
				<td class="pass-col"></td>
			</tr>
		</thead>
		<tbody>
			{#each shown as row (row.key)}
				{@const k = row.kind}
				<tr class:groups={k.family === 'groups'}>
					<th scope="row" class="kind-col">
						<span class="swatch" aria-hidden="true">
							{#if k.family === 'groups'}
								<svg viewBox="0 0 10 10"><rect x="1" y="1" width="8" height="8" fill={color(k)} /></svg>
							{:else}
								<svg viewBox="0 0 10 10"><circle cx="5" cy="5" r="3.6" fill="none" stroke={color(k)} stroke-width="1.6" /></svg>
							{/if}
						</span>
						<span class="name">{row.name}</span>
						{#if row.note}<span class="row-note">{row.note}</span>{/if}
					</th>
					{#each MEASURES as m}
						{@const b = k[m.key as MeasureKey]}
						{@const r = real[m.key as MeasureKey]}
						<td class="strip-cell">
							<span class="phone-name">{m.short}</span>
							<svg viewBox="0 0 {W} {H}" role="img" aria-label={describe(k, row.name, m.short.toLowerCase(), b, r)}>
								{#each m.ticks as t}
									<line x1={x(t, m.max)} x2={x(t, m.max)} y1="2" y2={H - 2} class="grid" />
								{/each}
								{#if b}
									{#each b.values as v, i (i)}
										{#if k.family === 'groups'}
											<rect x={x(v, m.max) - 2.2} y={H / 2 - 2.2} width="4.4" height="4.4" fill={color(k)} fill-opacity="0.45" />
										{:else}
											<circle cx={x(v, m.max)} cy={H / 2} r="2.6" fill="none" stroke={color(k)} stroke-opacity="0.7" stroke-width="1" />
										{/if}
									{/each}
								{:else}
									<text x={PAD} y={H / 2 + 4} class="not-run">not run</text>
								{/if}
								{#if b}<line x1={x(r, m.max)} x2={x(r, m.max)} y1="0" y2={H} class="real" />{/if}
							</svg>
							{#if b}
								{@const v = verdictOf(b)}
								<span class="verdict" class:ok={v === 'matches'}
									>{v === 'matches' ? 'Matches' : v === 'too bunched' ? 'Too bunched' : 'Too smooth'}{construction[k.key]?.includes(m.key)
										? ', by construction'
										: ''} <span class="count">({words(b)})</span></span
								>
							{/if}
						</td>
					{/each}
					<td class="pass-col">
						<span class="phone-name">Replication</span>
						<span class="pass">{k.pass}</span> <span class="count">of {k.surveys} pass</span>
					</td>
				</tr>
			{/each}
		</tbody>
	</table>
	<figcaption>
		One mark per simulated survey: <span class="key"
			><svg viewBox="0 0 10 10" aria-hidden="true"><rect x="1" y="1" width="8" height="8" fill={WORLD.types} /></svg>squares</span
		>
		have groups,
		<span class="key"
			><svg viewBox="0 0 10 10" aria-hidden="true"
				><circle cx="5" cy="5" r="3.6" fill="none" stroke={WORLD.scales} stroke-width="1.6" /></svg
			>circles</span
		>
		have none. The black line is the real children. Higher bunching means positions cluster in fewer places. Each kind has 50 surveys
		for bunching (100 for the 10% closer groups on two scales) and 100 for replication.
	</figcaption>
</figure>

<style>
	.strips {
		margin: 1.5rem 0;
		max-width: 64rem;
	}
	table {
		border-collapse: collapse;
		width: 100%;
		font-size: var(--step--1);
	}
	caption {
		text-align: left;
		margin-bottom: 0.6rem;
		max-width: 46rem;
		line-height: 1.4;
	}
	th,
	td {
		text-align: left;
		vertical-align: top;
		padding: 0.35rem 0.6rem 0.35rem 0;
	}
	thead th {
		font-weight: 600;
		border-bottom: 1px solid var(--rule);
	}
	tbody tr {
		border-bottom: 1px solid var(--rule);
	}
	tbody tr.groups + tr:not(.groups) {
		border-top: 2px solid var(--ink-2);
	}
	.kind-col {
		width: 14rem;
	}
	.pass-col {
		width: 8rem;
	}
	.axis td {
		padding-block: 0.1rem 0;
	}
	tbody th {
		font-weight: 400;
	}
	.swatch svg,
	.key svg {
		display: inline-block;
		width: 0.8rem;
		height: 0.8rem;
		vertical-align: -0.05rem;
		margin-right: 0.35rem;
	}
	.name {
		font-weight: 600;
	}
	.row-note {
		display: block;
		color: var(--ink-2);
		margin-top: 0.15rem;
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
		stroke-width: 0.6;
	}
	.real {
		stroke: var(--ink);
		stroke-width: 2.2;
	}
	.tick {
		font-size: 10px;
		fill: var(--ink-2);
		font-variant-numeric: tabular-nums;
	}
	.real-label {
		font-size: 10.5px;
		font-weight: 600;
		fill: var(--ink);
	}
	.not-run {
		font-size: 10px;
		fill: var(--ink-2);
	}
	.verdict {
		display: block;
		margin-top: 0.1rem;
		color: var(--ink-2);
		line-height: 1.3;
	}
	.verdict.ok {
		color: var(--ink);
		font-weight: 600;
	}
	.count {
		font-weight: 400;
		color: var(--ink-2);
		font-variant-numeric: tabular-nums;
	}
	.pass {
		font-weight: 600;
		font-variant-numeric: tabular-nums;
	}
	.key {
		white-space: nowrap;
	}
	figcaption {
		margin-top: 0.6rem;
		font-size: var(--step--1);
		color: var(--ink-2);
		max-width: 46rem;
	}
	.phone-name {
		display: none;
	}
	/* On a phone each kind becomes a block: its name, then the two strips side by side, then its replication count. */
	@media (max-width: 40rem) {
		thead tr:first-child {
			display: none;
		}
		table,
		tbody,
		thead,
		caption {
			display: block;
		}
		tr {
			display: grid;
			grid-template-columns: 1fr 1fr;
			column-gap: 0.75rem;
			padding-block: 0.5rem;
		}
		.axis {
			padding-block: 0;
		}
		.kind-col,
		.pass-col {
			grid-column: 1 / -1;
			width: auto;
		}
		.axis .kind-col,
		.axis .pass-col {
			display: none;
		}
		th,
		td {
			padding: 0.15rem 0;
		}
		.phone-name {
			display: block;
			font-size: 0.8em;
			color: var(--ink-2);
		}
		.axis .phone-name {
			font-weight: 600;
			color: var(--ink);
		}
		.pass-col .phone-name {
			display: inline;
			margin-right: 0.35rem;
		}
		.tick {
			font-size: 17px;
		}
		.real-label {
			font-size: 16px;
		}
		.axis svg {
			overflow: visible;
		}
	}
</style>
