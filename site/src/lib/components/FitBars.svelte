<!--
	How much worse each model fits than the best one, allowing for model size (a difference
	in BIC). Groups of several sizes against two to five continuous scales. A gap of 10 is
	conventionally strong evidence, so the axis is marked at 10 to give the bars a yardstick.
-->
<script lang="ts">
	import type { Evidence } from '#lib/data.ts';
	import { WORLD } from '#lib/groups.ts';
	import { linear } from '#lib/scale.ts';

	let { evidence, scales }: { evidence: Evidence; scales: Record<string, number> } = $props();

	const groups = $derived(evidence.model_comparison.filter((m) => m.family === 'latent class').sort((a, b) => a.size - b.size));
	const bestGroups = $derived(groups.reduce((a, b) => (b.bic < a.bic ? b : a)));
	const rows = $derived.by(() => {
		const all = [
			{ label: 'Four groups (ours)', bic: groups.find((g) => g.size === 4)!.bic, color: WORLD.types },
			{ label: `${bestGroups.size} groups (the best number of groups)`, bic: bestGroups.bic, color: WORLD.types },
			...Object.entries(scales).map(([d, bic]) => ({ label: `${d} scales, no groups`, bic, color: WORLD.scales }))
		];
		const best = Math.min(...all.map((r) => r.bic));
		return all.map((r) => ({ ...r, gap: r.bic - best }));
	});
	const W = 860;
	const LEFT = 270;
	const ROW = 28;
	const max = $derived(Math.max(...rows.map((r) => r.gap)) * 1.08);
	const x = $derived(linear([0, max], [LEFT, W - 60]));
	const count = (v: number) => Math.round(v).toLocaleString('en-US');
</script>

<figure>
	<svg viewBox="0 0 {W} {rows.length * ROW + 34}" role="img" aria-label="How much worse each model fits than the best, allowing for model size: {rows.map((r) => `${r.label} ${count(r.gap)}`).join('; ')}">
		{#each rows as row, i}
			<text x="0" y={i * ROW + ROW / 2 + 4} class="label">{row.label}</text>
			{#if row.gap === 0}
				<text x={LEFT} y={i * ROW + ROW / 2 + 4} class="value best">0 (the best fit)</text>
			{:else}
				<rect x={LEFT} y={i * ROW + 6} width={x(row.gap) - LEFT} height={ROW - 12} fill={row.color} fill-opacity="0.8" />
				<text x={x(row.gap) + 6} y={i * ROW + ROW / 2 + 4} class="value">{count(row.gap)}</text>
			{/if}
		{/each}
		<line x1={x(10)} x2={x(10)} y1="0" y2={rows.length * ROW + 6} stroke="#1c2230" stroke-dasharray="3 3" />
		<text x={x(10) + 5} y={rows.length * ROW + 22} class="mark">10: by convention, strong evidence against a model</text>
	</svg>
	<figcaption>
		How much worse each model fits the 18 answers than the best one, after a penalty for the model's size (a difference in the
		Bayesian information criterion). Longer is worse.
	</figcaption>
</figure>

<style>
	figure {
		margin: 1.25rem 0 0;
		max-width: 56rem;
	}
	svg {
		display: block;
		width: 100%;
	}
	figcaption {
		margin-top: 0.4rem;
		font-size: var(--step--1);
		color: var(--ink-2);
		max-width: 46rem;
	}
	.label {
		font-size: 13px;
		fill: var(--ink);
	}
	.value {
		font-size: 12.5px;
		fill: var(--ink);
		font-weight: 600;
	}
	.best {
		font-weight: 600;
	}
	.mark {
		font-size: 11.5px;
		fill: var(--ink-2);
	}
</style>
