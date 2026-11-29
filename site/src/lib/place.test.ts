import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { Children, Model, Profiles } from './data.ts';
import { bestCuts, bestGroups, cutAgreement, placeAnswers, quadrant } from './place.ts';

const read = <T>(name: string) => JSON.parse(readFileSync(new URL(`../../static/data/${name}`, import.meta.url), 'utf8')) as T;
const model = read<Model>('model.json');
const profiles = read<Profiles>('profiles.json');

describe('placeAnswers', () => {
	it('reproduces the published group probabilities for the 50 most common sets of answers', () => {
		for (let i = 0; i < 50; i++) {
			const answers = [...profiles.answers[i]].map(Number);
			const placed = placeAnswers(answers, model);
			placed.forEach((p, g) => expect(p).toBeCloseTo(profiles.class_probabilities[i][g], 2));
		}
	});

	it('handles every diagnosis at once without underflow', () => {
		const placed = placeAnswers(new Array(18).fill(1), model);
		expect(placed.reduce((a, b) => a + b, 0)).toBeCloseTo(1, 9);
		expect(placed.every(Number.isFinite)).toBe(true);
	});
});

describe('cuts', () => {
	const children: Children = { n: 4, x: [-1, 1, -1, 1], y: [-1, -1, 1, 1], sharp_x: [], sharp_y: [], profile: [] };
	const groups = Uint8Array.from([0, 1, 2, 3]);

	it('numbers quadrants like the four groups', () => {
		expect([quadrant(-1, -1, 0, 0), quadrant(1, -1, 0, 0), quadrant(-1, 1, 0, 0), quadrant(1, 1, 0, 0)]).toEqual([0, 1, 2, 3]);
	});

	it('scores cuts and finds the best pair', () => {
		expect(cutAgreement(children, groups, 0, 0)).toBe(1);
		expect(cutAgreement(children, groups, 2, 2)).toBe(0.25);
		expect(bestCuts(children, groups, 1, 0.5).agreement).toBe(1);
	});

	it('runs on the real children', () => {
		const real = read<Children>('children.json');
		const best = bestCuts(real, bestGroups(real, profiles));
		expect(best.agreement).toBeGreaterThan(0.6);
	});
});
