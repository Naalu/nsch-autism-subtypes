<!--
	The followed row of answers across every re-run of the sorting: one square per re-run, in
	order, colored by the group those answers were put in. Pressing "Replay" fills the squares
	one at a time while two tallies count up, so the reader watches the same answers change
	label. Without motion (or before the replay) the finished strip is drawn at once.
-->
<script lang="ts">
	import { GROUP_COLORS } from '#lib/groups.ts';

	interface Props {
		/** The group the row was put in, for each re-run in order (site group numbers). */
		sequence: number[];
		names: string[];
	}
	let { sequence, names }: Props = $props();

	const groups = $derived([...new Set(sequence)].sort((a, b) => sequence.filter((g) => g === b).length - sequence.filter((g) => g === a).length));
	let shown = $state<number | null>(null);
	let timer: ReturnType<typeof setInterval> | undefined;
	const visible = $derived(shown ?? sequence.length);
	const count = (group: number) => sequence.slice(0, visible).filter((g) => g === group).length;

	function replay() {
		clearInterval(timer);
		if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
			shown = null;
			return;
		}
		shown = 0;
		timer = setInterval(() => {
			shown = (shown ?? 0) + 1;
			if (shown >= sequence.length) {
				clearInterval(timer);
				shown = null;
			}
		}, 25);
	}
	$effect(() => () => clearInterval(timer));
</script>

<figure class="flip">
	<div class="head">
		<p class="tally" aria-live="polite">
			{#each groups as group, i}
				<span><span class="swatch" class:alt={i > 0} style:background-color={GROUP_COLORS[group]} aria-hidden="true"></span><strong>{count(group)}</strong> {names[group]}</span>{#if i < groups.length - 1}<span
						class="sep"
						aria-hidden="true"></span
					>{/if}
			{/each}
			<span class="of">of {visible} re-runs</span>
		</p>
		<button type="button" onclick={replay}>Replay the {sequence.length} re-runs</button>
	</div>
	<div class="strip" role="img" aria-label="Across {sequence.length} re-runs, the same answers were put in {groups.map((g) => `${names[g]} ${sequence.filter((x) => x === g).length} times`).join(' and ')}.">
		{#each sequence as group, i}
			<span class="cell" class:alt={i < visible && group !== groups[0]} style:background-color={i < visible ? GROUP_COLORS[group] : 'transparent'}></span>
		{/each}
	</div>
	<figcaption>
		Each square is one re-run of the sorting on a fresh draw of families, in order. Its color is the group the answers ADHD and
		anxiety, and nothing else, were put in that time; squares for the second group are also striped.
	</figcaption>
</figure>

<style>
	/* A second cue besides color: the second group's squares carry diagonal stripes. */
	.alt {
		background-image: repeating-linear-gradient(45deg, transparent 0 2px, rgb(255 255 255 / 0.75) 2px 4px);
	}
	.flip {
		margin: 1.5rem 0;
		max-width: 46rem;
	}
	.head {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		justify-content: space-between;
		gap: 0.5rem 1rem;
		margin-bottom: 0.6rem;
	}
	.tally {
		margin: 0;
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 0.25rem 0.75rem;
		font-variant-numeric: tabular-nums;
	}
	.tally strong {
		font-family: var(--serif);
		font-size: var(--step-2);
		font-weight: 600;
		margin-right: 0.25rem;
	}
	.swatch {
		display: inline-block;
		width: 0.8em;
		height: 0.8em;
		margin-right: 0.35rem;
		border-radius: 2px;
	}
	.sep {
		width: 1px;
		height: 1.2em;
		background: var(--rule);
	}
	.of {
		color: var(--ink-2);
		font-size: var(--step--1);
	}
	button {
		font: inherit;
		font-size: var(--step--1);
		background: #fff;
		border: 1px solid var(--ink);
		border-radius: 4px;
		padding: 0.25rem 0.75rem;
		cursor: pointer;
	}
	.strip {
		display: grid;
		grid-template-columns: repeat(40, minmax(0, 1fr));
		gap: 2px;
	}
	.cell {
		aspect-ratio: 1;
		border-radius: 2px;
		outline: 1px solid var(--rule);
		outline-offset: -1px;
	}
	figcaption {
		margin-top: 0.6rem;
		font-size: var(--step--1);
		color: var(--ink-2);
	}
	@media (max-width: 30rem) {
		.strip {
			grid-template-columns: repeat(20, minmax(0, 1fr));
		}
	}
</style>
