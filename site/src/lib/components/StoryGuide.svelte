<!--
	A sticky guide to the story's steps. It shows where the reader is, what each step is for,
	and lets them jump. The current step is the section crossing the upper part of the window.
-->
<script lang="ts">
	import { onMount } from 'svelte';

	interface Step {
		id: string;
		label: string;
	}
	let { steps }: { steps: Step[] } = $props();

	let current = $state(0);

	onMount(() => {
		if (typeof IntersectionObserver === 'undefined') return;
		const observer = new IntersectionObserver(
			(entries) => {
				for (const entry of entries) {
					if (entry.isIntersecting) current = steps.findIndex((s) => s.id === entry.target.id);
				}
			},
			{ rootMargin: '-25% 0px -70% 0px' }
		);
		for (const step of steps) {
			const el = document.getElementById(step.id);
			if (el) observer.observe(el);
		}
		return () => observer.disconnect();
	});
</script>

<nav class="guide" aria-label="Steps of the story">
	<ol class="wide">
		{#each steps as step, i}
			<li>
				<a href="#{step.id}" aria-current={i === current ? 'step' : undefined}>
					<span class="n num">{i + 1}</span><span class="label">{step.label}</span>
				</a>
			</li>
		{/each}
	</ol>
</nav>

<style>
	.guide {
		position: sticky;
		top: 0;
		z-index: 5;
		background: color-mix(in srgb, var(--bg) 92%, transparent);
		backdrop-filter: blur(6px);
		border-bottom: 1px solid var(--rule);
	}
	ol {
		list-style: none;
		margin-block: 0;
		padding-block: 0.5rem;
		display: flex;
		gap: 0.25rem 1.25rem;
		overflow-x: auto;
		font-size: var(--step--1);
	}
	a {
		display: flex;
		align-items: center;
		gap: 0.4rem;
		text-decoration: none;
		color: var(--ink-2);
		white-space: nowrap;
		padding-block: 0.15rem;
	}
	.n {
		display: inline-grid;
		place-items: center;
		width: 1.4rem;
		height: 1.4rem;
		border-radius: 50%;
		border: 1px solid var(--rule);
		font-size: 0.75rem;
		background: #fff;
		transition:
			background 200ms,
			color 200ms,
			border-color 200ms;
	}
	a[aria-current='step'] {
		color: var(--ink);
		font-weight: 600;
	}
	a[aria-current='step'] .n {
		background: var(--ink);
		border-color: var(--ink);
		color: #fff;
	}
	@media (max-width: 62rem) {
		a:not([aria-current='step']) .label {
			position: absolute;
			width: 1px;
			height: 1px;
			overflow: hidden;
			clip-path: inset(50%);
			white-space: nowrap;
		}
		a {
			position: relative;
		}
		ol {
			gap: 0.5rem;
		}
	}
</style>
