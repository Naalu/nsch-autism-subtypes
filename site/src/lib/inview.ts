/**
 * A Svelte action that adds the class "armed" at once and "inview" the first time the
 * element scrolls into view, so a figure's marks can move into place as the reader
 * arrives (style the waiting state as `.armed:not(.inview)`). Readers who ask for reduced
 * motion, browsers without IntersectionObserver, and pages without script never arm.
 */
export function inview(node: HTMLElement, options: { threshold?: number } = {}) {
	const reduce = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
	if (reduce || typeof IntersectionObserver === 'undefined') return {};
	// "armed" marks the element as waiting; without it (no script) everything shows in place.
	node.classList.add('armed');
	const observer = new IntersectionObserver(
		(entries) => {
			if (entries.some((entry) => entry.isIntersecting)) {
				node.classList.add('inview');
				observer.disconnect();
			}
		},
		{ threshold: options.threshold ?? 0.35 }
	);
	observer.observe(node);
	return { destroy: () => observer.disconnect() };
}
