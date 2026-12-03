<!--
	The two rival pictures, drawn as schematics before any data: children as separate types,
	and children spread along two scales that a sorting method cuts into groups anyway. The
	dots are invented for the drawing (a fixed pseudo-random pattern), not survey data.
-->
<script lang="ts">
	import { WORLD } from '#lib/groups.ts';

	const S = 200;

	/** A small deterministic generator, so the drawing is the same on every visit and in the prerendered HTML. */
	function generator(seed: number) {
		let state = seed;
		const uniform = () => {
			state = (state * 1664525 + 1013904223) % 4294967296;
			return state / 4294967296;
		};
		return () => {
			const u = Math.max(uniform(), 1e-9);
			return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * uniform());
		};
	}

	function clumps() {
		const normal = generator(7);
		const centers = [
			[58, 142],
			[142, 142],
			[58, 58],
			[142, 58]
		];
		return centers.flatMap(([cx, cy]) => Array.from({ length: 45 }, () => ({ x: cx + normal() * 11, y: cy + normal() * 11 })));
	}

	function cloud() {
		const normal = generator(11);
		return Array.from({ length: 180 }, () => ({ x: 100 + normal() * 30, y: 100 + normal() * 30 }));
	}

	const types = clumps();
	const scales = cloud();
</script>

<div class="pictures">
	<figure>
		<svg viewBox="0 0 {S} {S}" role="img" aria-label="Schematic: four separate clumps of dots with empty space between them">
			<rect width={S} height={S} fill="#fff" />
			{#each types as p}
				<circle cx={p.x} cy={p.y} r="2.2" fill={WORLD.types} fill-opacity="0.75" />
			{/each}
		</svg>
		<figcaption>
			<svg class="key" viewBox="0 0 14 14" aria-hidden="true"><rect x="3" y="3" width="8" height="8" fill={WORLD.types} /></svg><strong>Types.</strong> Children come in kinds. Each kind has its own usual set of diagnoses, and few
			children fall in between.
		</figcaption>
	</figure>
	<figure>
		<svg viewBox="0 0 {S} {S}" role="img" aria-label="Schematic: one smooth cloud of dots, divided into four parts by two straight lines">
			<rect width={S} height={S} fill="#fff" />
			{#each scales as p}
				<circle cx={p.x} cy={p.y} r="2.2" fill={WORLD.scales} fill-opacity="0.7" />
			{/each}
			<line x1="100" x2="100" y1="10" y2="190" class="cut" />
			<line x1="10" x2="190" y1="100" y2="100" class="cut" />
		</svg>
		<figcaption>
			<svg class="key" viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="4.5" fill={WORLD.scales} /></svg><strong>Scales.</strong> Children differ by degree along two scales. Ask a sorting method for four
			groups and it cuts the spread into four anyway.
		</figcaption>
	</figure>
</div>

<style>
	.key {
		width: 0.85em;
		height: 0.85em;
		margin-right: 0.3em;
		vertical-align: -0.05em;
	}
	.pictures {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 15rem));
		gap: 1.5rem 2.5rem;
		margin-block: 1.25rem;
	}
	@media (max-width: 34rem) {
		.pictures {
			grid-template-columns: minmax(0, 15rem);
		}
	}
	figure {
		margin: 0;
	}
	svg {
		display: block;
		width: 100%;
		height: auto;
		outline: 1px solid var(--rule);
		border-radius: 4px;
	}
	.cut {
		stroke: var(--ink);
		stroke-width: 1;
		stroke-dasharray: 4 3;
	}
	figcaption {
		margin-top: 0.5rem;
		font-size: var(--step--1);
		line-height: 1.45;
	}
</style>
