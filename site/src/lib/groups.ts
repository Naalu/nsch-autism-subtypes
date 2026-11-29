/**
 * Colors and labels. The four group colors mean "this group" everywhere on the site and
 * nothing else. They were checked with the dataviz palette validator against the page
 * background: every pair separates under protan, deutan and tritan simulation (worst
 * ΔE 8.2) and for normal vision (worst 15.8). The gray is deliberately a neutral, for the
 * group with fewer reported diagnoses, and is below 3:1 contrast, so groups are always labeled in
 * text as well.
 */
export const GROUP_COLORS = ['#969ba8', '#0b78a8', '#6b46c1', '#bf5a2a'] as const;

/**
 * Colors for groups 5 to 8, used only when the reader asks for more than four groups.
 * Slots 0 to 3 are the four groups' colors; a group keeps its slot as the number of
 * groups changes (see model.json by_k color_slot). All eight were checked together:
 * every adjacent pair separates under protan, deutan and tritan simulation (worst ΔE 8.2).
 */
export const SLOT_COLORS = [...GROUP_COLORS, '#1f8a70', '#a03a9a', '#9a7a00', '#c2417a'] as const;

/**
 * The two made-up worlds the real children are compared with, wherever they appear:
 * slate blue for children made up from the two scales with no groups, amber for children
 * made up from four separate types. The real children are always ink. The pair was
 * checked on its own (ΔE 26.8 under the worst color-vision simulation) and marks also
 * differ in shape, so color is never the only cue.
 */
export const WORLD = { scales: '#475063', types: '#c98500' } as const;

/** Ink for "has this condition" when the map is colored by one condition. */
export const INK = '#1c2230';
/** Faint dot: "does not have this condition", or a combination whose answers are not shown. */
export const FAINT = '#c3c9d2';

/** A child is drawn faded when no group has at least this probability. */
export const CONFIDENT = 0.8;

/** Short names for the 18 conditions, for compact labels. Keys are the survey flags. */
export const CONDITION_SHORT: Record<string, string> = {
	adhd: 'ADHD',
	anxiety: 'Anxiety',
	depression: 'Depression',
	behavior: 'Behavior problems',
	dev_delay: 'Developmental delay',
	intellectual: 'Intellectual disability',
	speech: 'Speech or language disorder',
	learning: 'Learning disability',
	tourette: 'Tourette syndrome',
	asthma: 'Asthma',
	epilepsy: 'Epilepsy',
	headache: 'Headaches',
	heart: 'Heart condition',
	cerebral_palsy: 'Cerebral palsy',
	blood: 'Blood disorder',
	down_syndrome: 'Down syndrome',
	deafness: 'Hearing problems',
	blindness: 'Vision problems'
};

/** The three families the conditions are shown in, in survey order. */
export const CONDITION_FAMILIES = [
	{ name: 'Mental health and behavior', flags: ['adhd', 'anxiety', 'depression', 'behavior'] },
	{ name: 'Developmental and language', flags: ['dev_delay', 'intellectual', 'speech', 'learning'] },
	{
		name: 'Other conditions',
		flags: ['tourette', 'asthma', 'epilepsy', 'headache', 'heart', 'cerebral_palsy', 'blood', 'down_syndrome', 'deafness', 'blindness']
	}
] as const;

/** A condition's short name as it reads inside a sentence: lowercase unless it starts with a name or acronym. */
export function inSentence(name: string): string {
	return /^(ADHD|Down|Tourette)/.test(name) ? name : name.charAt(0).toLowerCase() + name.slice(1);
}

export function percent(p: number, digits = 0): string {
	return `${(100 * p).toFixed(digits)}%`;
}
