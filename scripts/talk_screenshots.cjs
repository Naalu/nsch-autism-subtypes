const { chromium } = require('playwright'); const out = process.argv[2];
(async () => {
  const b = await chromium.launch(); const base = 'http://localhost:4173/nsch-autism-subtypes/';
  const p = await b.newPage({ viewport: { width: 1000, height: 620 }, deviceScaleFactor: 2 });
  await p.goto(base); await p.getByRole('application').first().waitFor(); await p.waitForTimeout(1500);
  await p.screenshot({ path: `${out}/home.png` });
  await p.goto(base + 'explore/'); await p.getByRole('application').first().waitFor(); await p.waitForTimeout(1500);
  await p.screenshot({ path: `${out}/explore.png` });
  await b.close();
})();
