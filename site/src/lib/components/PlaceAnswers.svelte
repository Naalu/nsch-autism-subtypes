<!--
	How the four-group model treats a set of answers. The reader starts from an example or
	ticks diagnoses; the page shows the model's fit for those answers and how many children
	in the survey share them. It is not a screening tool, and the note says so beside it.
-->
<script lang="ts">
	import type { Model, Profiles } from '#lib/data.ts';
	import { CONDITION_FAMILIES, CONDITION_SHORT } from '#lib/groups.ts';
	import { sharedText } from '#lib/describe.ts';
	import { placeAnswers } from '#lib/place.ts';
	import ProbabilityBar from './ProbabilityBar.svelte';

	let { model, profiles, total }: { model: Model; profiles: Profiles; total: number } = $props();

	const EXAMPLES = [
		{ label: 'ADHD and anxiety', flags: ['adhd', 'anxiety'] },
		{ label: 'Speech, delay and learning', flags: ['speech', 'dev_delay', 'learning'] },
		{ label: 'Anxiety, depression and behavior', flags: ['anxiety', 'depression', 'behavior', 'adhd'] },
		{ label: 'None of the 18', flags: [] as string[] }
	];

	let checked = $state<Record<string, boolean>>(Object.fromEntries(EXAMPLES[0].flags.map((f) => [f, true])));

	const answers = $derived(model.conditions.map((c) => (checked[c.flag] ? 1 : 0)));
	const placed = $derived(placeAnswers(answers, model));
	const index = $derived(profiles.answers.indexOf(answers.join('')));

	function use(flags: readonly string[]) {
		checked = Object.fromEntries(flags.map((f) => [f, true]));
	}
</script>

<div class="place">
	<p class="caveat">
		This shows how the four-group model treats a set of answers. It is not a test, and it says nothing about which group, if any, a
		particular child is in.
	</p>
	<div class="examples" role="group" aria-label="Start from an example">
		<span>Start from</span>
		{#each EXAMPLES as example}
			<button type="button" onclick={() => use(example.flags)}>{example.label}</button>
		{/each}
	</div>
	<div class="grid">
		{#each CONDITION_FAMILIES as family}
			<fieldset>
				<legend>{family.name}</legend>
				{#each family.flags as flag}
					<label><input type="checkbox" bind:checked={checked[flag]} />{CONDITION_SHORT[flag]}</label>
				{/each}
			</fieldset>
		{/each}
	</div>
	<div class="result" aria-live="polite">
		<p class="fit">Four-group model's fit for these answers</p>
		<ProbabilityBar probabilities={placed} groups={model.classes} />
		<p class="shared">{index >= 0 ? sharedText(profiles.count[index], total) : `None of the ${total.toLocaleString('en-US')} children has exactly these answers.`}</p>
	</div>
</div>

<style>
	.place {
		max-width: 52rem;
		font-size: var(--step--1);
	}
	.caveat {
		border-left: 2px solid var(--ink);
		padding-left: 0.75rem;
		color: var(--ink-2);
	}
	.examples {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem;
		margin-block: 1rem;
	}
	.examples span {
		font-weight: 600;
	}
	button {
		font: inherit;
		color: var(--ink);
		background: #fff;
		border: 1px solid var(--rule);
		border-radius: 999px;
		padding: 0.25rem 0.8rem;
		cursor: pointer;
	}
	.grid {
		display: grid;
		grid-template-columns: 1fr 1fr 2fr;
		gap: 1rem 2rem;
	}
	@media (max-width: 46rem) {
		.grid {
			grid-template-columns: 1fr;
		}
	}
	fieldset {
		border: 0;
		margin: 0;
		padding: 0;
		display: grid;
		gap: 0.25rem;
		align-content: start;
	}
	fieldset:last-child {
		grid-template-columns: repeat(auto-fill, minmax(11rem, 1fr));
	}
	legend {
		color: var(--ink-2);
		margin-bottom: 0.4rem;
		padding: 0;
	}
	label {
		display: flex;
		gap: 0.5rem;
		align-items: center;
	}
	input[type='checkbox'] {
		accent-color: var(--ink);
		width: 1rem;
		height: 1rem;
	}
	.result {
		margin-top: 1.5rem;
		max-width: 30rem;
	}
	.fit {
		font-weight: 600;
		margin-bottom: 0.4rem;
	}
	.shared {
		color: var(--ink-2);
		margin-top: 0.75rem;
	}
</style>
