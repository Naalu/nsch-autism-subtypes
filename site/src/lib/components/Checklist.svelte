<!--
	The validation checklist for subtyping studies (Agelink van Rentergem, Deserno and Geurts
	2021, who reviewed 156 autism subtyping studies), as plain questions, with what this
	project got on each, its verdict against pass marks set in advance, and how many of the
	reviewed studies ran that check at all.
-->
<script lang="ts">
	import type { Numbers } from '#lib/data.ts';

	let { numbers }: { numbers: Numbers } = $props();

	const v = (key: string) => numbers[key].value.toFixed(2);
	const AGREE = 0.65;
	const OVERLAP = 0.75;

	type Verdict = 'Passes' | 'Passes narrowly' | 'Passes in part' | 'Fails' | 'Not possible' | 'Done';
	const items: { question: string; result: string; verdict: Verdict; studies: string }[] = $derived([
		{
			question: 'Do the groups come back in a second sample?',
			result: `Sorted separately on 2016 to 2021 and on 2022 to 2024: agreement ${v('ari_heldout_years')}. Applied to the 2025 survey, set aside until the end: ${v('ari_2025')}. Fit again on ages 6 to 11 and on ages 12 to 17: ${v('ari_age_6_11')} and ${v('ari_age_12_17')}. Pass mark ${AGREE}.`,
			verdict: 'Passes',
			studies: '9%'
		},
		{
			question: 'Do the groups hold together when the children are resampled?',
			result: `The least stable group keeps an overlap of ${v('least_stable_jaccard_k4')} with itself. Pass mark ${OVERLAP}. We chose four using this test, so it is not an independent check.`,
			verdict: 'Passes',
			studies: '38%'
		},
		{
			question: 'Does a second version of the questions give the same groups?',
			result: `Using "has a provider ever said" instead of "has it now": agreement ${v('ari_ever_told')}. Pass mark ${AGREE}.`,
			verdict: 'Passes narrowly',
			studies: '6%'
		},
		{
			question: 'Does a second sorting method find the same groups?',
			result: `k-means, a different method, on the same children: agreement ${v('ari_kmeans')}. Pass mark ${AGREE}. The two methods find similar groups and disagree about where the borders fall.`,
			verdict: 'Fails',
			studies: '13%'
		},
		{
			question: 'Do the groups differ on something the sorting never saw?',
			result: 'Parents rate autism as severe far more often in two of the groups than in the other two. But the group label alone predicts that rating little better than a count of diagnoses.',
			verdict: 'Passes in part',
			studies: '88%'
		},
		{
			question: 'Do the same children stay in their group later, and do groups predict later outcomes?',
			result: 'The survey asks about each child once.',
			verdict: 'Not possible',
			studies: '3% each'
		},
		{
			question: 'Were the pass marks set before looking at the results?',
			result: 'Yes: they are in the project proposal and in the first commit of the code.',
			verdict: 'Done',
			studies: 'not scored'
		}
	]);
</script>

<!-- The table can scroll sideways at middle widths; a scrollable region must be reachable by keyboard. -->
<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<div class="scroll" role="region" aria-label="The checklist" tabindex="0">
	<table>
		<thead>
			<tr>
				<th scope="col">The checklist asks</th>
				<th scope="col">What we got</th>
				<th scope="col">Verdict</th>
				<th scope="col">Share of the 156 reviewed studies that ran it</th>
			</tr>
		</thead>
		<tbody>
			{#each items as item}
				<tr>
					<th scope="row">{item.question}</th>
					<td>{item.result}</td>
					<td class="verdict" data-verdict={item.verdict}><span class="mark" aria-hidden="true"></span>{item.verdict}</td>
					<td class="num studies"><span class="phone-label">Share of the 156 reviewed studies that ran it: </span>{item.studies}</td>
				</tr>
			{/each}
		</tbody>
	</table>
</div>

<style>
	.scroll {
		overflow-x: auto;
		max-width: 60rem;
		margin-block: 1.25rem;
	}
	table {
		border-collapse: collapse;
		width: 100%;
		min-width: 38rem;
		font-size: var(--step--1);
	}
	th,
	td {
		text-align: left;
		vertical-align: top;
		padding: 0.55rem 1rem 0.55rem 0;
		border-top: 1px solid var(--rule);
		font-weight: 400;
		line-height: 1.45;
	}
	thead th {
		border-top: 0;
		font-weight: 600;
		vertical-align: bottom;
	}
	tbody th {
		font-weight: 600;
		width: 30%;
	}
	.verdict {
		white-space: nowrap;
		font-weight: 600;
	}
	.mark {
		display: inline-block;
		width: 0.7rem;
		height: 0.7rem;
		border-radius: 50%;
		border: 2px solid var(--ink);
		margin-right: 0.45rem;
		vertical-align: -0.05em;
		background: var(--ink);
	}
	.verdict[data-verdict='Fails'] .mark {
		background: transparent;
	}
	.verdict[data-verdict='Passes narrowly'] .mark,
	.verdict[data-verdict='Passes in part'] .mark {
		background: linear-gradient(90deg, var(--ink) 50%, transparent 50%);
	}
	.verdict[data-verdict='Not possible'] {
		color: var(--ink-2);
		font-weight: 400;
	}
	.verdict[data-verdict='Not possible'] .mark {
		border-style: dashed;
		border-color: var(--ink-2);
		background: transparent;
	}
	.phone-label {
		display: none;
	}
	/* On a phone each check becomes a stacked block, so the verdict is never off screen. */
	@media (max-width: 40rem) {
		table {
			min-width: 0;
		}
		thead {
			position: absolute;
			width: 1px;
			height: 1px;
			overflow: hidden;
			clip-path: inset(50%);
		}
		tbody tr {
			display: grid;
			padding-block: 0.75rem;
			border-top: 1px solid var(--rule);
		}
		tbody th,
		tbody td {
			display: block;
			width: auto;
			padding: 0.1rem 0;
			border-top: 0;
		}
		.verdict {
			order: -1;
		}
		.studies {
			color: var(--ink-2);
		}
		.phone-label {
			display: inline;
		}
	}
</style>
