<!--
	A small "?" that opens a note in place, under the sentence it follows. For detail a
	specialist wants and a general reader can skip: the page must read fully with every note
	closed. Tap or Enter opens it, so it works on phones and from the keyboard; hover does
	nothing, because hover does not exist on a phone.
-->
<script lang="ts">
	import type { Snippet } from 'svelte';

	let { label = 'More detail', children }: { label?: string; children: Snippet } = $props();
	const id = $props.id();
	let open = $state(false);
</script>

<button type="button" class="mark" aria-expanded={open} aria-controls="{id}-note" onclick={() => (open = !open)}
	><span aria-hidden="true">?</span><span class="visually-hidden">{label}</span></button
>{#if open}<span class="note" id="{id}-note" role="note">{@render children()}</span>{/if}

<style>
	.mark {
		display: inline-grid;
		place-items: center;
		width: 1.15em;
		height: 1.15em;
		margin-left: 0.2em;
		padding: 0;
		vertical-align: 0.15em;
		font: 600 0.7em/1 var(--font);
		color: var(--ink-2);
		background: #fff;
		border: 1px solid var(--rule);
		border-radius: 50%;
		cursor: pointer;
	}
	.mark[aria-expanded='true'] {
		color: #fff;
		background: var(--ink);
		border-color: var(--ink);
	}
	.mark:focus-visible {
		outline: 2px solid var(--ink);
		outline-offset: 2px;
	}
	.note {
		display: block;
		margin: 0.5rem 0 0.25rem;
		padding: 0.6rem 0.85rem;
		font-family: var(--font);
		font-size: var(--step--1);
		line-height: 1.45;
		color: var(--ink);
		background: #fff;
		border-left: 3px solid var(--ink);
	}
</style>
