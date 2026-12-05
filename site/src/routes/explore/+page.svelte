<script lang="ts">
	import { onMount } from 'svelte';
	import ChildMap from '#lib/components/ChildMap.svelte';
	import CutsTool from '#lib/components/CutsTool.svelte';
	import PlaceAnswers from '#lib/components/PlaceAnswers.svelte';
	import { loadData, type Children, type Profiles } from '#lib/data.ts';
	import { CONDITION_FAMILIES, CONDITION_SHORT } from '#lib/groups.ts';

	let { data } = $props();

	let map = $state<{ children: Children; profiles: Profiles } | null>(null);
	let failure = $state<string | null>(null);
	let colorBy = $state('group');
	let k = $state(4);

	const n = $derived(data.numbers.children.value.toLocaleString('en-US'));
	const stability = $derived(data.model.by_k.find((b) => b.k === k)?.least_stable_jaccard ?? null);

	onMount(async () => {
		try {
			const [children, profiles] = await Promise.all([loadData<Children>('children.json'), loadData<Profiles>('profiles.json')]);
			map = { children, profiles };
		} catch (error) {
			failure = error instanceof Error ? error.message : String(error);
		}
	});
</script>

<svelte:head>
	<title>Explore: Subtypes or scales?</title>
</svelte:head>

<article>
	<section class="wide intro">
		<h1>Explore</h1>
		<p class="prose">
			The same {n} children as the story, with every control. Recolor them by any diagnosis or by any number of groups, try to
			reproduce the four groups with two straight cuts, and see how the model treats a set of answers.
		</p>
	</section>

	{#if failure}
		<p class="wide" role="alert">The children could not load. {failure} Reloading the page usually fixes this.</p>
	{:else if !map}
		<p class="wide loading">Loading the {n} children.</p>
	{:else}
		<section class="wide step" aria-labelledby="map-heading">
			<h2 id="map-heading">The map, every way</h2>
			<div class="controls">
				<label>
					<span>Color by</span>
					<select bind:value={colorBy}>
						<option value="group">groups</option>
						{#each CONDITION_FAMILIES as family}
							<optgroup label={family.name}>
								{#each family.flags as flag}
									<option value={flag}>{CONDITION_SHORT[flag]}</option>
								{/each}
							</optgroup>
						{/each}
					</select>
				</label>
				{#if colorBy === 'group'}
					<label class="k">
						<span>Number of groups: <strong class="num">{k}</strong></span>
						<input type="range" min="2" max="8" step="1" bind:value={k} aria-valuetext="{k} groups" />
					</label>
				{/if}
			</div>
			{#if colorBy === 'group'}
				<p class="hint">
					{#if k === 4}
						The four groups of the story. Faded dots are children whose best-fitting group has less than 80% probability.
					{:else}
						{k} groups. Each takes the color of the group it overlaps most at the neighboring number, so a group keeps its color as
						you move the slider; new groups get new colors.
						{#if stability !== null}
							When the children are resampled, the least stable of these groups keeps an overlap of {stability.toFixed(2)}{stability <
							0.75
								? ', below the usual bar of 0.75'
								: ''}.
						{/if}
					{/if}
				</p>
			{/if}
			<ChildMap children={map.children} profiles={map.profiles} model={data.model} {colorBy} {k} label="Map of {n} autistic children" />
		</section>

		<section class="wide step" aria-labelledby="cuts-heading">
			<h2 id="cuts-heading">Draw your own cuts</h2>
			<p class="prose">
				If the four groups are the four corners of two scales, then two straight cuts, one across and one up, should hand most
				children to the same group the model does. Move the cuts and watch the count. By chance alone about a quarter of children
				would match; the best two cuts match about three in four. Separate types could also sit in four corners, so this shows
				how simple the groups are and does not by itself rule types out.
			</p>
			<CutsTool children={map.children} profiles={map.profiles} model={data.model} />
			<p class="hint">
				Each dot is one random draw of where a child's answers place them, so some children land across a cut by chance, and
				that holds the count down. Using each child's average position instead, two cuts reproduce the four groups at an agreement
				of 0.80, which counts as good (Figure 3 in both papers).
			</p>
		</section>

		<section class="wide step" aria-labelledby="place-heading">
			<h2 id="place-heading">How the model places a set of answers</h2>
			<p class="prose">
				Tick any set of diagnoses to see where the model puts those answers and how sure it is.
			</p>
			<PlaceAnswers model={data.model} profiles={map.profiles} total={map.children.n} />
		</section>
	{/if}
</article>

<style>
	.intro {
		padding-block: clamp(2rem, 5vw, 3.5rem) 0;
	}
	.step {
		padding-block: 2.5rem 1rem;
	}
	.controls {
		display: flex;
		flex-wrap: wrap;
		gap: 1rem 2.5rem;
		align-items: end;
		margin-block: 1rem 0.5rem;
		font-size: var(--step--1);
	}
	.controls label {
		display: grid;
		gap: 0.3rem;
	}
	.k {
		min-width: 14rem;
	}
	select {
		font: inherit;
		color: var(--ink);
		background: #fff;
		border: 1px solid var(--rule);
		border-radius: 4px;
		padding: 0.3rem 0.5rem;
	}
	input[type='range'] {
		accent-color: var(--ink);
	}
	.hint,
	.loading {
		font-size: var(--step--1);
		color: var(--ink-2);
		max-width: 40rem;
	}
</style>
