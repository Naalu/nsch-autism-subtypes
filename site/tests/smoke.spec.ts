import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Locator, type Page } from '@playwright/test';

const desktopOnly = (isMobile: boolean) => test.skip(isMobile, 'needs a mouse');
const phoneOnly = (isMobile: boolean) => test.skip(!isMobile, 'phone layout');

async function openMap(page: Page): Promise<{ map: Locator; box: { x: number; y: number; width: number; height: number } }> {
	await page.goto('./');
	const map = page.getByRole('application');
	await map.scrollIntoViewIfNeeded();
	return { map, box: (await map.boundingBox())! };
}

/** Hover across the upper right of the map until the description lists only some diagnoses. */
async function findLongList(page: Page, map: Locator, box: { x: number; y: number; width: number; height: number }) {
	const tip = map.locator('.tip');
	for (let fx = 0.55; fx < 0.9; fx += 0.02) {
		await page.mouse.move(box.x + box.width * fx, box.y + box.height * 0.35);
		if ((await tip.count()) > 0 && /and \d+ more/.test(await tip.innerText())) return tip;
	}
	throw new Error('no dot with a shortened list of diagnoses found');
}

test('the opening is in the HTML before any script runs', async ({ browser }) => {
	const context = await browser.newContext({ javaScriptEnabled: false });
	const page = await context.newPage();
	await page.goto('./');
	await expect(page.getByRole('heading', { level: 1 })).toContainText('passed most of the standard checks for subtypes');
	await expect(page.getByText(/So did \d+ of 100 sets of simulated\s+children with no types/)).toBeVisible();
	await expect(page.getByRole('img', { name: /^Set [ABC]: children not yet sorted/ })).toHaveCount(3);
	await expect(page.getByText(/which \d+ children happen to share/)).toBeVisible();
	await expect(page.getByText('Nothing here can tell you which group, if any, a particular child is in')).toBeVisible();
	await context.close();
});

test('the map draws and labels the groups', async ({ page }) => {
	const { map } = await openMap(page);
	await expect(map).toBeVisible();
	await expect(page.getByText('fewer reported diagnoses').first()).toBeVisible();
});

test('pointing at a dot describes its answers without a year or a verdict on the child', async ({ page, isMobile }) => {
	desktopOnly(isMobile);
	const { map, box } = await openMap(page);
	await page.mouse.move(box.x + box.width * 0.45, box.y + box.height * 0.55);
	const tip = map.locator('.tip');
	await expect(tip).toContainText("best fit for these answers");
	await expect(tip).not.toContainText(/20\d\d/);
});

test('a pinned description expands, and the keyboard reaches its buttons', async ({ page, isMobile }) => {
	desktopOnly(isMobile);
	const { map, box } = await openMap(page);
	const tip = await findLongList(page, map, box);
	await page.mouse.down();
	await page.mouse.up();
	await page.keyboard.press('Tab');
	await expect(tip.getByRole('button', { name: 'Show all' })).toBeFocused();
	await page.keyboard.press('Enter');
	await expect(tip).not.toContainText(/and \d+ more/);
	await tip.getByRole('button', { name: 'Close' }).click();
	await expect(tip).toHaveCount(0);
	await expect(map).toBeFocused();
});

test('the arrow keys move between children and speak only then', async ({ page, isMobile }) => {
	desktopOnly(isMobile);
	const { map, box } = await openMap(page);
	const readout = page.locator('figure.map [aria-live="polite"]');
	await page.mouse.move(box.x + box.width * 0.45, box.y + box.height * 0.55);
	await expect(readout).toBeEmpty();
	await map.focus();
	await page.keyboard.press('ArrowRight');
	await expect(readout).toContainText('best fit for these answers');
});

test('on a phone, a tap pins a dot below the map and nothing scrolls sideways', async ({ page, isMobile }) => {
	phoneOnly(isMobile);
	const { map, box } = await openMap(page);
	await map.dispatchEvent('pointerdown', { pointerType: 'touch', clientX: box.x + 10, clientY: box.y + 10 });
	await expect(page.locator('.tip')).toHaveCount(0);
	await page.touchscreen.tap(box.x + box.width * 0.6, box.y + box.height * 0.4);
	await expect(page.locator('.tip.static')).toBeVisible();
	const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
	expect(overflow).toBeLessThanOrEqual(0);
});

test('methods: the year figure steps through the survey years', async ({ page }) => {
	await page.goto('methods/');
	const figure = page.locator('section[aria-labelledby="years"]');
	await expect(figure.locator('output')).toHaveText('2016');
	await expect(figure).toContainText('the numbers are for 2016');
	await figure.getByRole('button', { name: '2020' }).click();
	await expect(figure.locator('output')).toHaveText('2020');
	await figure.getByRole('button', { name: 'Play' }).click();
	await expect(figure.locator('output')).toHaveText('2021', { timeout: 3000 });
});

test('guessing which set was built from types names all three and moves focus to the answer', async ({ page }) => {
	await page.goto('./');
	const opening = page.locator('section.opening');
	await expect(opening.getByText('The real children', { exact: true })).toHaveCount(0);
	await opening.getByRole('button', { name: 'Sort each into four groups' }).click();
	await expect(opening.getByRole('img', { name: /^Set [ABC]: children sorted into four groups/ })).toHaveCount(3);
	await opening.getByRole('button', { name: 'B', exact: true }).click();
	const status = opening.getByRole('status');
	await expect(status).toContainText('It was C. B is the real children');
	await expect(status).toBeFocused();
	await expect(opening.getByText('The real children', { exact: true })).toHaveCount(1);
	const results = await new AxeBuilder({ page }).include('section.opening').analyze();
	expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
});

test('the evidence steps are in the HTML with their numbers', async ({ browser }) => {
	const context = await browser.newContext({ javaScriptEnabled: false });
	const page = await context.newPage();
	await page.goto('./');
	const checks = page.locator('section[aria-labelledby="checks-h"]');
	await expect(checks.locator('details.fold tbody tr')).toHaveCount(7);
	await expect(checks).toContainText(/so do \d+ of the 100 sets with no\s+types/);
	await expect(checks.getByRole('img')).toHaveCount(4);
	await expect(checks).toContainText(/No types: \d+ of 100 sets\s+pass/);
	await expect(checks).toContainText(/group in \d+ of the redraws/);
	const difference = page.locator('section[aria-labelledby="difference-h"]');
	await expect(difference.getByRole('img')).toHaveCount(2);
	await expect(difference).toContainText('Four scales fit best');
	await expect(page.getByText('We found no good evidence that these children come in types.')).toBeVisible();
	await expect(page.getByRole('link', { name: 'draw your own two cuts on the map' })).toBeVisible();
	await context.close();
});

test('on a phone nothing on the story scrolls sideways', async ({ page, isMobile }) => {
	phoneOnly(isMobile);
	await page.goto('./');
	await page.getByRole('application').waitFor();
	await page.getByRole('button', { name: 'Sort each into four groups' }).click();
	await page.getByRole('button', { name: "I can't tell" }).click();
	const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
	expect(overflow).toBeLessThanOrEqual(0);
});

test('every page is reachable under the subpath', async ({ page }) => {
	for (const [link, heading] of [
		['Explore', 'Explore'],
		['Methods and paper', 'Methods and paper'],
		['Story', 'Our four groups of autistic children']
	]) {
		await page.goto('./');
		await page.getByRole('navigation').getByRole('link', { name: link, exact: true }).click();
		await expect(page.getByRole('heading', { level: 1 })).toContainText(heading);
	}
});

test('the guide lists the five steps, jumps to one and marks where the reader is', async ({ page }) => {
	await page.goto('./');
	const guide = page.getByRole('navigation', { name: 'Steps of the story' });
	await expect(guide.getByRole('link')).toHaveCount(5);
	await guide.getByRole('link', { name: /They pass/ }).click();
	await expect(page.locator('#checks')).toBeInViewport();
	await expect(guide.locator('[aria-current="step"]')).toContainText('They pass');
});

test('a term in the story links to its glossary entry', async ({ page }) => {
	await page.goto('./');
	await page.getByRole('link', { name: 'agreement', exact: true }).click();
	await expect(page.getByRole('heading', { level: 1 })).toContainText('Methods and paper');
	await expect(page.locator('#g-agreement')).toBeInViewport();
});

test('the story has no detectable accessibility violations', async ({ page }) => {
	await openMap(page);
	const results = await new AxeBuilder({ page }).analyze();
	expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
});

test('explore: the number of groups recolors the map with a legend', async ({ page }) => {
	await page.goto('explore/');
	const map = page.getByRole('application');
	await expect(map).toBeVisible();
	const slider = page.getByRole('slider', { name: /Number of groups/ });
	await slider.fill('5');
	await expect(page.getByText(/5 groups\. Each takes the color/)).toBeVisible();
	await expect(page.locator('figure.map .legend li')).toHaveCount(5);
	await expect(page.getByText(/below the usual bar of 0\.75/)).toBeVisible();
});

test('explore: the best cuts score at least as well as any other pair', async ({ page }) => {
	await page.goto('explore/');
	const section = page.locator('section[aria-labelledby="cuts-heading"]');
	const score = section.locator('.score strong');
	await expect(score).toBeVisible();
	const before = parseFloat(await score.innerText());
	await section.getByRole('button', { name: 'Show the best cuts' }).click();
	const after = parseFloat(await score.innerText());
	expect(after).toBeGreaterThanOrEqual(before);
	await expect(section.locator('.best strong')).toHaveText(`${after}%`);
});

test('explore: placing a set of answers matches the story example', async ({ page }) => {
	await page.goto('explore/');
	const section = page.locator('section[aria-labelledby="place-heading"]');
	await expect(section.getByText('It is not a test')).toBeVisible();
	await expect(section).toContainText('147 of the 8,891 children have exactly these answers.');
	await section.getByRole('button', { name: 'None of the 18' }).click();
	await expect(section).toContainText(/of the 8,891 children have exactly these answers/);
	await section.getByRole('checkbox', { name: 'Epilepsy' }).check();
	await section.getByRole('checkbox', { name: 'Vision problems' }).check();
	await section.getByRole('checkbox', { name: 'Hearing problems' }).check();
	await section.getByRole('checkbox', { name: 'Asthma' }).check();
	await section.getByRole('checkbox', { name: 'Heart condition' }).check();
	await expect(section).toContainText(/children have exactly these answers|None of the 8,891 children/);
});

test('methods: every check is in the HTML with real and simulated values', async ({ browser }) => {
	const context = await browser.newContext({ javaScriptEnabled: false });
	const page = await context.newPage();
	await page.goto('methods/');
	const rows = page.locator('section[aria-labelledby="checks"] .table-wrap tbody tr');
	await expect(rows).toHaveCount(10);
	await expect(page.locator('#reuse')).toContainText('simulated null');
	await expect(page.locator('#made-up')).toBeVisible();
	await expect(rows.first()).toContainText('0.71');
	await expect(page.locator('main').getByRole('link', { name: 'paper', exact: true })).toHaveAttribute('href', /\/paper$/);
	await context.close();
});

test('explore and methods have no detectable accessibility violations', async ({ page }) => {
	for (const path of ['explore/', 'methods/']) {
		await page.goto(path);
		await page.waitForLoadState('networkidle');
		const results = await new AxeBuilder({ page }).analyze();
		expect(results.violations.map((v) => `${path} ${v.id}: ${v.help}`)).toEqual([]);
	}
});

test('moving the pass mark recounts who passes', async ({ page }) => {
	await page.goto('./');
	const chart = page.locator('figure.checks');
	const tally = chart.locator('.tally');
	await expect(tally).toContainText('4 of 4');
	await expect(tally).toContainText(/67 of 100/);
	await chart.getByRole('slider').fill('0.8');
	await expect(tally).toContainText('0 of 4');
	await expect(tally).toContainText(/7 of 100/);
	await expect(tally).toContainText(/75 of 100/);
	await chart.getByRole('button', { name: /Back to our mark/ }).click();
	await expect(tally).toContainText('4 of 4');
});
