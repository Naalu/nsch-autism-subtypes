<!--
	The story's recurring summary: the four ways the children could be, in order from most
	clumped to smoothest, with the ones a check has ruled out grayed and marked in words. The
	story draws it after each check, so the reader watches the possibilities narrow. The
	order is conceptual, not a measured axis; the evidence for each verdict is in the note
	under it and in the step's own chart. On a phone the ruler stands on end, most clumped at
	the top.
-->
<script lang="ts">
	export interface Zone {
		/** The description, as defined on the page. */
		label: string;
		/** Still possible after the checks so far, or ruled out. */
		open: boolean;
		/** The evidence for the verdict, one short line with its numbers. */
		note: string;
	}

	interface Props {
		/** What the reader has just seen, e.g. "After replication". */
		title: string;
		zones: Zone[];
		/** When set, a bracket over the zones still open, with this label. */
		verdict?: string;
	}
	let { title, zones, verdict }: Props = $props();
	const id = $props.id();

	const first = $derived(zones.findIndex((z) => z.open));
	const last = $derived(zones.length - 1 - [...zones].reverse().findIndex((z) => z.open));
	const anyOpen = $derived(first >= 0);
</script>

<figure class="ruler" aria-labelledby="{id}-title">
	<figcaption id="{id}-title" class="title">{title}<span class="phone-order">&nbsp;(most clumped first)</span></figcaption>
	{#if verdict && anyOpen}
		<div class="bracket" style:--from={first + 1} style:--to={last + 2}>
			<span>{verdict}</span>
		</div>
	{/if}
	<ol class="zones">
		{#each zones as zone}
			<li class:out={!zone.open} class:here={verdict && zone.open}>
				{#if verdict && zone.open}<p class="here-label">{verdict}</p>{/if}
				<p class="label">{zone.label}</p>
				<p class="status">{zone.open ? 'Still possible' : 'Ruled out'}</p>
				<p class="note">{zone.note}</p>
			</li>
		{/each}
	</ol>
	<div class="ends" aria-hidden="true">
		<span>More clumped</span>
		<span>Smoother</span>
	</div>
</figure>

<style>
	.ruler {
		margin: 1.75rem 0;
		max-width: 60rem;
		font-size: var(--step--1);
	}
	.title {
		font-weight: 600;
		margin-bottom: 0.6rem;
	}
	.phone-order {
		display: none;
		font-weight: 400;
		color: var(--ink-2);
	}
	.bracket {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		margin-bottom: 0.35rem;
	}
	.bracket span {
		grid-column: var(--from) / var(--to);
		border: 2px solid var(--ink);
		border-bottom: none;
		padding: 0.15rem 0.6rem 0.35rem;
		font-weight: 600;
		text-align: center;
		line-height: 1.3;
	}
	.zones {
		list-style: none;
		margin: 0;
		padding: 0;
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: 3px;
	}
	li {
		background: #fff;
		border-top: 4px solid var(--ink);
		padding: 0.6rem 0.75rem 0.75rem;
		line-height: 1.35;
	}
	li.out {
		background: transparent;
		border-top-color: var(--faint);
		color: var(--ink-2);
		background-image: repeating-linear-gradient(135deg, transparent 0 6px, rgba(28, 34, 48, 0.05) 6px 8px);
	}
	p {
		margin: 0;
	}
	/* On a wide screen the bracket marks the open zones; on a phone each open zone says so itself. */
	.here-label {
		display: none;
		font-weight: 600;
		margin-bottom: 0.2rem;
	}
	.label {
		font-weight: 600;
		color: var(--ink);
	}
	.out .label {
		color: var(--ink-2);
		text-decoration: line-through;
		text-decoration-thickness: 1px;
	}
	.status {
		margin-top: 0.15rem;
		font-weight: 600;
	}
	.out .status {
		font-weight: 400;
	}
	.note {
		margin-top: 0.35rem;
		color: var(--ink-2);
		font-variant-numeric: tabular-nums;
	}
	.ends {
		display: flex;
		justify-content: space-between;
		margin-top: 0.35rem;
		color: var(--ink-2);
	}
	.ends span:first-child::before {
		content: '← ';
	}
	.ends span:last-child::after {
		content: ' →';
	}
	@media (max-width: 40rem) {
		.zones {
			grid-template-columns: minmax(0, 1fr);
		}
		.bracket {
			display: none;
		}
		li.here {
			border-left: 3px solid var(--ink);
		}
		.here-label {
			display: block;
		}
		.ends {
			display: none;
		}
		.phone-order {
			display: inline;
		}
	}
</style>
