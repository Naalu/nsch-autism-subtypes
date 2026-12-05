import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Locator, type Page } from "@playwright/test";

const desktopOnly = (isMobile: boolean) => test.skip(isMobile, "needs a mouse");
const phoneOnly = (isMobile: boolean) => test.skip(!isMobile, "phone layout");

async function openMap(
  page: Page,
): Promise<{
  map: Locator;
  box: { x: number; y: number; width: number; height: number };
}> {
  await page.goto("./");
  const map = page.getByRole("application");
  await map.scrollIntoViewIfNeeded();
  return { map, box: (await map.boundingBox())! };
}

/** Hover across the upper right of the map until the description lists only some diagnoses. */
async function findLongList(
  page: Page,
  map: Locator,
  box: { x: number; y: number; width: number; height: number },
) {
  const tip = map.locator(".tip");
  for (let fx = 0.55; fx < 0.9; fx += 0.02) {
    await page.mouse.move(box.x + box.width * fx, box.y + box.height * 0.35);
    if ((await tip.count()) > 0 && /and \d+ more/.test(await tip.innerText()))
      return tip;
  }
  throw new Error("no dot with a shortened list of diagnoses found");
}

test("the opening is in the HTML before any script runs", async ({
  browser,
}) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto("./");
  await expect(page.getByRole("heading", { level: 1 })).toContainText(
    /Studies sort autistic children into subtypes and find the same ones again in new data\. Does that show the subtypes exist\?/,
  );
  await expect(
    page.getByText(
      /So did \d+ to \d+ of every 100 surveys we simulated with no groups/,
    ),
  ).toBeVisible();
  await expect(
    page.locator("#apart figure.separation").getByRole("img"),
  ).toHaveCount(1);
  await expect(
    page.locator("#fit figure.fit-strips").getByRole("img"),
  ).toHaveCount(2);
  await expect(page.getByText(/have\s+exactly those answers/)).toBeVisible();
  await expect(
    page.getByText("nothing here can tell you which group your child is in"),
  ).toBeVisible();
  await context.close();
});

test("the map draws and labels the groups", async ({ page }) => {
  const { map } = await openMap(page);
  await expect(map).toBeVisible();
  await expect(
    page.getByText("fewer reported diagnoses").first(),
  ).toBeVisible();
});

test("pointing at a dot describes its answers without a year or a verdict on the child", async ({
  page,
  isMobile,
}) => {
  desktopOnly(isMobile);
  const { map, box } = await openMap(page);
  await page.mouse.move(box.x + box.width * 0.45, box.y + box.height * 0.55);
  const tip = map.locator(".tip");
  await expect(tip).toContainText("best fit for these answers");
  await expect(tip).not.toContainText(/20\d\d/);
});

test("a pinned description expands, and the keyboard reaches its buttons", async ({
  page,
  isMobile,
}) => {
  desktopOnly(isMobile);
  const { map, box } = await openMap(page);
  const tip = await findLongList(page, map, box);
  await page.mouse.down();
  await page.mouse.up();
  await page.keyboard.press("Tab");
  await expect(tip.getByRole("button", { name: "Show all" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(tip).not.toContainText(/and \d+ more/);
  await tip.getByRole("button", { name: "Close" }).click();
  await expect(tip).toHaveCount(0);
  await expect(map).toBeFocused();
});

test("the arrow keys move between children and speak only then", async ({
  page,
  isMobile,
}) => {
  desktopOnly(isMobile);
  const { map, box } = await openMap(page);
  const readout = page.locator('figure.map [aria-live="polite"]');
  await page.mouse.move(box.x + box.width * 0.45, box.y + box.height * 0.55);
  await expect(readout).toBeEmpty();
  await map.focus();
  await page.keyboard.press("ArrowRight");
  await expect(readout).toContainText("best fit for these answers");
});

test("on a phone, a tap pins a dot below the map and nothing scrolls sideways", async ({
  page,
  isMobile,
}) => {
  phoneOnly(isMobile);
  const { map, box } = await openMap(page);
  await map.dispatchEvent("pointerdown", {
    pointerType: "touch",
    clientX: box.x + 10,
    clientY: box.y + 10,
  });
  await expect(page.locator(".tip")).toHaveCount(0);
  await page.touchscreen.tap(box.x + box.width * 0.6, box.y + box.height * 0.4);
  await expect(page.locator(".tip.static")).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
});

test("methods: the year figure steps through the survey years", async ({
  page,
}) => {
  await page.goto("methods/");
  const figure = page.locator('section[aria-labelledby="years"]');
  await expect(figure.locator("output")).toHaveText("2016");
  await expect(figure).toContainText("the numbers are for 2016");
  await figure.getByRole("button", { name: "2020" }).click();
  await expect(figure.locator("output")).toHaveText("2020");
  await figure.getByRole("button", { name: "Play" }).click();
  await expect(figure.locator("output")).toHaveText("2021", { timeout: 3000 });
});

test("the bunching strips on Evidence show every kind with its verdicts, and steps 3 and 4 pass an accessibility scan", async ({
  page,
}) => {
  await page.goto("evidence/");
  const figure = page.locator(
    'section[aria-labelledby="bunching"] figure.strips',
  );
  await expect(figure.locator("tbody tr")).toHaveCount(9);
  await expect(figure).toContainText("Matches, by construction");
  await expect(figure).toContainText("Too bunched");
  await expect(figure).toContainText("Too smooth");
  await page.goto("./");
  await expect(page.locator("#apart figure.separation")).toHaveCount(1);
  const results = await new AxeBuilder({ page })
    .include("#apart")
    .include("#fit")
    .analyze();
  expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
});

test("the story steps are in the HTML with their numbers", async ({
  browser,
}) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto("./");
  const child = page.locator("#child");
  await expect(child).toContainText(
    /group \d+ times and in the[\s\S]+?group \d+ times/,
  );
  await expect(
    child.getByRole("img", { name: /re-runs, the same answers were put in/ }),
  ).toHaveCount(1);
  const tests = page.locator("#tests");
  await expect(tests).toContainText(
    /With no groups at all, \d+ to \d+ of 100 passed/,
  );
  await expect(tests).toContainText(
    /\d+ of 100\s+surveys\s+with no groups \(two bells\)/,
  );
  const apart = page.locator("#apart");
  await expect(apart.getByRole("img")).not.toHaveCount(0);
  await expect(apart.locator("figure.separation")).toContainText(
    "Two bells, 40% apart",
  );
  await expect(apart).toContainText(
    /two bells of the two-bell model 40% further apart/,
  );
  const fit = page.locator("#fit");
  await expect(fit.locator("figure.fit-strips")).toContainText(
    "Eight groups as fitted",
  );
  await expect(fit).toContainText(
    /Only surveys without groups favor scales by as much as the real children do/,
  );
  await expect(page.locator("#meaning .conclusion")).toContainText(
    /The fit score can tell scales from the usual kind of group/,
  );
  await expect(
    page.getByRole("link", { name: "study in Nature Genetics" }),
  ).toHaveAttribute("href", /s41588-025-02224-z/);
  await context.close();
});

test("on a phone nothing on the story scrolls sideways", async ({
  page,
  isMobile,
}) => {
  phoneOnly(isMobile);
  await page.goto("./");
  await page.getByRole("application").waitFor();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
});

test("every page is reachable under the subpath", async ({ page }) => {
  for (const [link, heading] of [
    ["Evidence", "Evidence"],
    ["Explore", "Explore"],
    ["Methods and paper", "Methods and paper"],
    ["Story", "Studies sort autistic children into subtypes"],
  ]) {
    await page.goto("./");
    await page
      .getByRole("navigation", { name: "Pages" })
      .getByRole("link", { name: link, exact: true })
      .click();
    await expect(page.getByRole("heading", { level: 1 })).toContainText(
      heading,
    );
  }
});

test("the guide lists the five steps, jumps to one and marks where the reader is", async ({
  page,
}) => {
  await page.goto("./");
  const guide = page.getByRole("navigation", { name: "Steps of the story" });
  await expect(guide.getByRole("link")).toHaveCount(5);
  await guide
    .getByRole("link", { name: /Replication passes without groups/ })
    .click();
  await expect(page.locator("#tests")).toBeInViewport();
  await expect(guide.locator('[aria-current="step"]')).toContainText(
    "Replication passes without groups",
  );
});

test("a note opens in place under its sentence, and the replay counts every re-run", async ({
  page,
}) => {
  await page.goto("./");
  const tests = page.locator("#tests");
  const mark = tests.getByRole("button", {
    name: "About the score and the pass mark",
  });
  await expect(mark).toHaveAttribute("aria-expanded", "false");
  await mark.click();
  await expect(mark).toHaveAttribute("aria-expanded", "true");
  await expect(tests.getByRole("note")).toContainText("adjusted Rand index");
  await expect(
    tests.getByRole("link", { name: "Steinley 2004" }),
  ).toBeVisible();
  const flip = page.locator("figure.flip");
  await flip.getByRole("button", { name: /Replay/ }).click();
  await expect(flip.locator(".of")).toHaveText("of 200 re-runs", {
    timeout: 10000,
  });
});

test("the story has no detectable accessibility violations", async ({
  page,
}) => {
  await openMap(page);
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
});

test("explore: the number of groups recolors the map with a legend", async ({
  page,
}) => {
  await page.goto("explore/");
  const map = page.getByRole("application");
  await expect(map).toBeVisible();
  const slider = page.getByRole("slider", { name: /Number of groups/ });
  await slider.fill("5");
  await expect(page.getByText(/5 groups\. Each takes the color/)).toBeVisible();
  await expect(page.locator("figure.map .legend li")).toHaveCount(5);
  await expect(page.getByText(/below the usual bar of 0\.75/)).toBeVisible();
});

test("explore: the best cuts score at least as well as any other pair", async ({
  page,
}) => {
  await page.goto("explore/");
  const section = page.locator('section[aria-labelledby="cuts-heading"]');
  const score = section.locator(".score strong");
  await expect(score).toBeVisible();
  const before = parseFloat(await score.innerText());
  await section.getByRole("button", { name: "Show the best cuts" }).click();
  const after = parseFloat(await score.innerText());
  expect(after).toBeGreaterThanOrEqual(before);
  await expect(section.locator(".best strong")).toHaveText(`${after}%`);
});

test("explore: placing a set of answers matches the story example", async ({
  page,
}) => {
  await page.goto("explore/");
  const section = page.locator('section[aria-labelledby="place-heading"]');
  await expect(section.getByText("It is not a test")).toBeVisible();
  await expect(section).toContainText(
    "147 of the 8,891 children have exactly these answers.",
  );
  await section.getByRole("button", { name: "None of the 18" }).click();
  await expect(section).toContainText(
    /of the 8,891 children have exactly these answers/,
  );
  await section.getByRole("checkbox", { name: "Epilepsy" }).check();
  await section.getByRole("checkbox", { name: "Vision problems" }).check();
  await section.getByRole("checkbox", { name: "Hearing problems" }).check();
  await section.getByRole("checkbox", { name: "Asthma" }).check();
  await section.getByRole("checkbox", { name: "Heart condition" }).check();
  await expect(section).toContainText(
    /children have exactly these answers|None of the 8,891 children/,
  );
});

test("evidence: every kind of simulated set is in the HTML with its pass counts", async ({
  browser,
}) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto("evidence/");
  const rows = page.locator(
    '#replication ~ .table-wrap tbody tr, section[aria-labelledby="replication"] .table-wrap tbody tr',
  );
  await expect(rows.first()).toContainText("0.709");
  await expect(
    page.locator('section[aria-labelledby="replication"]'),
  ).toContainText(/\d+ of 100/);
  await expect(page.locator("#recipe")).toBeVisible();
  await expect(page.locator(".refs li")).not.toHaveCount(0);
  await expect(
    page.locator('section[aria-labelledby="checklist"] tbody tr'),
  ).toHaveCount(7);
  await context.close();
});

test("evidence, explore and methods have no detectable accessibility violations", async ({
  page,
}) => {
  for (const path of ["evidence/", "explore/", "methods/"]) {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations.map((v) => `${path} ${v.id}: ${v.help}`)).toEqual(
      [],
    );
  }
});

test("moving the pass mark recounts who passes", async ({ page }) => {
  await page.goto("./");
  const chart = page.locator("#tests figure.checks");
  const tally = chart.locator(".tally");
  const noTypes = async () =>
    Number(
      (await tally.locator("p").nth(1).locator(".big").innerText()).split(
        " ",
      )[0],
    );
  await expect(tally).toContainText("4 of 4");
  const atOurMark = await noTypes();
  await chart.getByRole("slider").fill("0.8");
  await expect(tally).toContainText("0 of 4");
  expect(await noTypes()).toBeLessThan(atOurMark);
  await chart.getByRole("button", { name: /Our mark/ }).click();
  await expect(tally).toContainText("4 of 4");
  await chart
    .getByRole("button", { name: /Just above our lowest score/ })
    .click();
  await expect(tally).toContainText("3 of 4");
});
