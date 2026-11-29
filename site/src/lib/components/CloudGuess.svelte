<!--
	Three sets of children, unlabeled: the real survey, children made up from the four groups
	the model found as if they were separate types, and children made up from the two scales
	with no groups. All three are drawn the usual way, which assumes a bell curve. The reader
	guesses which was made from four groups; the answer names all three and shows what comes
	after (passed in as a snippet), the measurement that can tell them apart.
-->
<script lang="ts">
	import { tick, type Snippet } from 'svelte';
	import type { Clouds } from '#lib/data.ts';
	import CloudCanvas from './CloudCanvas.svelte';

	let { clouds, after }: { clouds: Clouds; after?: Snippet } = $props();

	const SETS = [
		{ key: 'continuum', letter: 'A', name: 'Made up with no groups' },
		{ key: 'real', letter: 'B', name: 'The real survey' },
		{ key: 'classes', letter: 'C', name: 'Made up from four separate groups' }
	] as const;
	const ANSWER = 'C';

	let guess = $state<string | null>(null);
	let feedbackEl: HTMLParagraphElement | undefined = $state();

	const feedback = $derived(
		guess === null
			? ''
			: guess === ANSWER
				? 'Right: C was made up from four separate groups. Drawn this way, though, all three look like one round cloud, so the picture alone could not have told you.'
				: guess === 'unsure'
					? 'Neither could we, drawn this way: all three look like one round cloud. C was made up from four separate groups.'
					: `C was the one made up from four separate groups, not ${guess}. Drawn this way, all three look like one round cloud.`
	);

	async function choose(letter: string) {
		guess = letter;
		await tick();
		feedbackEl?.focus();
	}
</script>

<div class="guess">
	<div class="row">
		{#each SETS as set}
			<figure>
				<CloudCanvas cloud={clouds[set.key]} label="Set {set.letter}{guess ? `: ${set.name}` : ''}, drawn assuming a bell curve" />
				<figcaption><strong>{set.letter}</strong>{#if guess}<span class="name">{set.name}</span>{/if}</figcaption>
			</figure>
		{/each}
	</div>

	{#if guess === null}
		<div class="choices" role="group" aria-label="Which one was made up from four separate groups?">
			<span>Which one was made up from four separate groups?</span>
			{#each SETS as set}
				<button type="button" onclick={() => choose(set.letter)}>{set.letter}</button>
			{/each}
			<button type="button" onclick={() => choose('unsure')}>I can't tell</button>
		</div>
	{/if}
	<p class="feedback" role="status" tabindex="-1" bind:this={feedbackEl}>{feedback}</p>
	{#if guess !== null && after}
		{@render after()}
	{/if}
</div>

<style>
	.guess {
		margin-top: 1.5rem;
		max-width: 46rem;
	}
	.row {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 1rem;
	}
	@media (max-width: 40rem) {
		.row {
			grid-template-columns: minmax(0, 16rem);
		}
	}
	figure {
		margin: 0;
	}
	figcaption {
		margin-top: 0.35rem;
		font-size: var(--step--1);
		display: flex;
		gap: 0.5rem;
		align-items: baseline;
	}
	.name {
		color: var(--ink-2);
	}
	.choices {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem;
		margin-top: 1rem;
		font-size: var(--step--1);
	}
	.choices span {
		font-weight: 600;
		margin-right: 0.25rem;
	}
	button {
		font: inherit;
		color: var(--ink);
		background: #fff;
		border: 1px solid var(--rule);
		border-radius: 999px;
		padding: 0.25rem 0.9rem;
		cursor: pointer;
	}
	button:hover {
		border-color: var(--ink);
	}
	.feedback {
		margin: 1rem 0 0;
		font-weight: 600;
	}
	.feedback:empty {
		margin: 0;
	}
	.feedback:focus {
		outline: none;
	}
</style>
