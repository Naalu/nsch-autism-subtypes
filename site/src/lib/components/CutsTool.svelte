<!--
	Draw two straight cuts on the map, one across and one up, and see how many children land
	in the quadrant that matches their best-fitting group. Click or tap to put the crossing
	point there, drag with a mouse, or use the two sliders.
-->
<script lang="ts">
	import { onMount } from 'svelte';
	import type { Children, Model, Profiles } from '#lib/data.ts';
	import { GROUP_COLORS, INK, percent } from '#lib/groups.ts';
	import { bestCuts, bestGroups, cutAgreement } from '#lib/place.ts';
	import { linear } from '#lib/scale.ts';

	let { children, profiles, model }: { children: Children; profiles: Profiles; model: Model } = $props();

	const LIMIT = 4;
	const CUT = 2.5;
	let width = $state(0);
	let canvas: HTMLCanvasElement | undefined = $state();
	let across = $state(-1.5);
	let up = $state(1.5);
	let dragging = false;
	let best = $state<{ across: number; up: number; agreement: number } | null>(null);

	const size = $derived(Math.max(240, Math.min(width, 520)));
	const sx = $derived(linear([-LIMIT, LIMIT], [0, size]));
	const sy = $derived(linear([-LIMIT, LIMIT], [size, 0]));
	const groups = $derived(bestGroups(children, profiles));
	const agreement = $derived(cutAgreement(children, groups, across, up));

	onMount(() => {
		// The grid search takes a moment; let the page paint first.
		setTimeout(() => (best = bestCuts(children, groups)), 50);
	});

	$effect(() => {
		if (!canvas || width === 0) return;
		const dpr = Math.min(window.devicePixelRatio || 1, 2);
		canvas.width = Math.round(size * dpr);
		canvas.height = Math.round(size * dpr);
		const ctx = canvas.getContext('2d')!;
		ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
		ctx.clearRect(0, 0, size, size);
		const r = Math.max(1.2, size / 330);
		for (let i = 0; i < children.n; i++) {
			ctx.globalAlpha = 0.55;
			ctx.fillStyle = GROUP_COLORS[groups[i]];
			ctx.beginPath();
			ctx.arc(sx(children.x[i]), sy(children.y[i]), r, 0, 2 * Math.PI);
			ctx.fill();
		}
		ctx.globalAlpha = 1;
		ctx.strokeStyle = INK;
		ctx.lineWidth = 2;
		ctx.beginPath();
		ctx.moveTo(sx(across), 0);
		ctx.lineTo(sx(across), size);
		ctx.moveTo(0, sy(up));
		ctx.lineTo(size, sy(up));
		ctx.stroke();
	});

	function place(event: PointerEvent | MouseEvent) {
		const rect = (event.currentTarget as HTMLElement).getBoundingClientRect();
		const clamp = (v: number) => Math.round(Math.max(-CUT, Math.min(CUT, v)) * 10) / 10;
		across = clamp(sx.invert(event.clientX - rect.left));
		up = clamp(sy.invert(event.clientY - rect.top));
	}
</script>

<div class="cuts">
	<div class="plot-column" bind:clientWidth={width}>
		<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
		<div
			class="plot"
			style:width="{size}px"
			style:height="{size}px"
			onclick={place}
			onpointerdown={(e) => {
				if (e.pointerType === 'mouse') {
					dragging = true;
					place(e);
				}
			}}
			onpointermove={(e) => dragging && place(e)}
			onpointerup={() => (dragging = false)}
			onpointerleave={() => (dragging = false)}
		>
			<canvas bind:this={canvas} style:width="{size}px" style:height="{size}px" aria-hidden="true"></canvas>
		</div>
	</div>

	<div class="panel">
		<label>
			<span>Cut across the developmental and language scale at <strong class="num">{across.toFixed(1)}</strong></span>
			<input type="range" min={-CUT} max={CUT} step="0.1" bind:value={across} />
		</label>
		<label>
			<span>Cut across the mental-health and behavioral scale at <strong class="num">{up.toFixed(1)}</strong></span>
			<input type="range" min={-CUT} max={CUT} step="0.1" bind:value={up} />
		</label>
		<p class="score" aria-live="polite">
			Your cuts put <strong class="num">{percent(agreement)}</strong> of the children in the quadrant of their best-fitting group.
		</p>
		{#if best}
			<p class="best">
				The best pair of straight cuts reaches <strong class="num">{percent(best.agreement)}</strong>.
				<button type="button" onclick={() => best && ((across = best.across), (up = best.up))}>Show the best cuts</button>
			</p>
		{/if}
		<ul class="legend">
			{#each model.classes as g, i}
				<li><span class="key" style:background={GROUP_COLORS[i]}></span>{g.short_name}</li>
			{/each}
		</ul>
	</div>
</div>

<style>
	.cuts {
		display: grid;
		grid-template-columns: minmax(0, 520px) minmax(0, 20rem);
		gap: 1.5rem 2.5rem;
		align-items: start;
		margin-top: 1rem;
	}
	@media (max-width: 52rem) {
		.cuts {
			grid-template-columns: minmax(0, 1fr);
		}
	}
	.plot {
		position: relative;
		background: #fff;
		outline: 1px solid var(--rule);
		border-radius: 4px;
		cursor: crosshair;
		touch-action: pan-y;
	}
	canvas {
		position: absolute;
		inset: 0;
		display: block;
	}
	.panel {
		font-size: var(--step--1);
	}
	label {
		display: grid;
		gap: 0.3rem;
		margin-bottom: 1rem;
	}
	input[type='range'] {
		width: 100%;
		accent-color: var(--ink);
	}
	.score {
		font-size: var(--step-0);
	}
	.best button {
		font: inherit;
		color: var(--ink);
		background: #fff;
		border: 1px solid var(--rule);
		border-radius: 999px;
		padding: 0.2rem 0.8rem;
		margin-top: 0.4rem;
		cursor: pointer;
	}
	.legend {
		list-style: none;
		padding: 0;
		margin: 1rem 0 0;
		display: grid;
		gap: 0.2rem;
	}
	.key {
		display: inline-block;
		width: 0.6rem;
		height: 0.6rem;
		border-radius: 50%;
		margin-right: 0.4rem;
	}
</style>
