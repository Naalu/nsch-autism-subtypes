<!--
	The opening picture. Three sets of children, first drawn unsorted in one gray, then, when
	the reader asks, sorted into four groups by the same method and colored by the group most
	children in each tile were given, so the colors are seen as something the sorting adds: the
	real survey, simulated children with no types, and simulated children built from four
	types. All three come out as four tidy corners. The reader guesses which was built from
	types; the reply depends on the guess. Tiles, not dots, so the three stay legible side by
	side on a phone.
-->
<script lang="ts">
	import { tick } from 'svelte';
	import type { Extras } from '#lib/data.ts';
	import { GROUP_COLORS } from '#lib/groups.ts';

	let { sets, reveal = false }: { sets: Extras['sorted']; reveal?: boolean } = $props();

	const PANELS = [
		{ key: 'no_types', letter: 'A', name: 'Simulated, no types' },
		{ key: 'real', letter: 'B', name: 'The real children' },
		{ key: 'four_types', letter: 'C', name: 'Simulated, four types' }
	] as const;
	const ANSWER = 'C';

	const UNSORTED = '#c4b9a3';
	let pressed = $state(false);
	const sorted = $derived(reveal || pressed);
	let guess = $state<string | null>(null);
	let reply: HTMLParagraphElement | undefined = $state();
	const shown = $derived(reveal || guess !== null);

	const feedback = $derived(
		guess === null
			? ''
			: guess === ANSWER
				? 'Yes, C. But look how little separates it from the other two: the same sorting drew four tidy groups on all three, including A, which has no types in it at all.'
				: guess === 'unsure'
					? 'That is the honest answer. It was C, but the same sorting drew four tidy groups on all three, including A, which has no types in it at all.'
					: `It was C. ${guess === 'A' ? 'A has no types in it at all' : 'B is the real children'}, and the same sorting drew four tidy groups on it anyway.`
	);

	const most = (set: Extras['sorted']['real']) => Math.max(...set.tiles.map((t) => t[2]));

	async function choose(letter: string) {
		guess = letter;
		await tick();
		reply?.focus();
	}
</script>

<div class="sorted">
	<div class="row">
		{#each PANELS as panel}
			{@const set = sets[panel.key]}
			{@const top = most(set)}
			<figure>
				<svg viewBox="0 0 {set.n} {set.n}" role="img" aria-label="Set {panel.letter}{shown ? `, ${panel.name}` : ''}: {sorted ? 'children sorted into four groups, which fill four corners' : 'children not yet sorted, one cloud'}">
					{#each set.tiles as [ix, iy, count, group]}
						<rect x={ix + 0.04} y={set.n - 1 - iy + 0.04} width="0.92" height="0.92" fill={sorted ? GROUP_COLORS[group] : UNSORTED} fill-opacity={0.25 + 0.75 * Math.sqrt(count / top)} style:transition-delay="{sorted ? Math.round(Math.hypot(ix - set.n / 2, iy - set.n / 2) * 45) : 0}ms" />
					{/each}
				</svg>
				<figcaption><strong>{panel.letter}</strong>{#if shown}<span>{panel.name}</span>{/if}</figcaption>
			</figure>
		{/each}
	</div>
	{#if !sorted}
		<div class="choices">
			<span>Three sets of children, not yet sorted.</span>
			<button type="button" onclick={() => (pressed = true)}>Sort each into four groups</button>
		</div>
	{:else if !reveal}
		{#if guess === null}
			<div class="choices" role="group" aria-label="Which set was built from four types?">
				<span>One of these was built from four types. Which?</span>
				{#each PANELS as panel}
					<button type="button" onclick={() => choose(panel.letter)}>{panel.letter}</button>
				{/each}
				<button type="button" onclick={() => choose('unsure')}>I can't tell</button>
			</div>
		{:else}
			<p class="reply" role="status" tabindex="-1" bind:this={reply}>{feedback}</p>
		{/if}
	{/if}
</div>

<style>
	.row {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: clamp(0.5rem, 2vw, 1.5rem);
	}
	figure {
		margin: 0;
	}
	svg {
		display: block;
		width: 100%;
		background: #fff;
		border: 1px solid var(--rule);
	}
	figcaption {
		margin-top: 0.4rem;
		font-size: var(--step--1);
		display: flex;
		flex-wrap: wrap;
		gap: 0.1rem 0.5rem;
	}
	rect {
		transition: fill 700ms ease-out;
	}
	@media (prefers-reduced-motion: reduce) {
		rect {
			transition: none;
		}
	}
	.choices {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem;
		margin-top: 1rem;
		font-weight: 600;
	}
	button {
		font: inherit;
		font-weight: 600;
		min-width: 2.75rem;
		min-height: 2.75rem;
		padding: 0.3rem 0.9rem;
		color: var(--ink);
		background: #fff;
		border: 1px solid var(--ink);
		border-radius: 4px;
		cursor: pointer;
	}
	button:hover {
		background: var(--ink);
		color: #fff;
	}
	.reply {
		margin: 1rem 0 0;
		max-width: 44rem;
		font-weight: 600;
	}
	.reply:focus {
		outline: none;
	}
	@media (max-width: 34rem) {
		.row {
			grid-template-columns: minmax(0, 1fr);
			max-width: 22rem;
		}
	}
</style>
