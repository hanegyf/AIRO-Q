// Browser smoke test of the prototype front end against a running server (stub store). usage: node proto_ui_smoke.js BASE_URL
const { chromium } = require('playwright');

const base = process.argv[2];
const fail = (m) => { console.error('FAIL: ' + m); process.exit(1); };

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  // the bad upload below answers 400 on purpose; Chromium logs that status as a console error
page.on('console', (m) => { if (m.type() === 'error' && !m.text().startsWith('Failed to load resource: the server responded with a status of 400')) errors.push(m.text()); });
  await page.goto(base + '/');
  await page.waitForSelector('[data-testid="summary-card"]', { timeout: 15000 });
  const cards = page.locator('[data-testid="summary-card"]');
  if (await cards.count() !== 7) fail('expected 7 summary cards, got ' + await cards.count());
  const andText = await page.locator('[data-testid="summary-card"][data-router="AND"]').innerText();
  if (!andText.includes('24.4')) fail('AND card does not show 24.4%: ' + andText);
  const indText = await page.locator('[data-testid="summary-card"][data-router="IND"]').innerText();
  if (!indText.includes('69.0')) fail('IND card does not show 69.0%: ' + indText);
  if (await page.locator('[data-testid="dataset-select"]').count() !== 1) fail('no dataset select');
  if (await page.locator('[data-testid="seed-select"]').count() !== 1) fail('no seed select');

  await page.locator('[data-testid="tab-regions"]').click();
  await page.waitForSelector('[data-testid="region-row"]', { timeout: 10000 });
  if (await page.locator('[data-testid="region-row"]').count() !== 6) fail('expected 6 region rows');
  const open = async (id) => {
    await page.locator(`[data-testid="region-row"][data-region-id="${id}"]`).evaluate((e) => e.click());
    await page.waitForSelector('[data-testid="region-detail"]', { state: 'visible', timeout: 5000 });
    const t = async (k) => (await page.locator(`[data-testid="region-detail"] [data-testid="${k}"]`).first().innerText()).trim();
    return { C: await t('bit-C'), K: await t('bit-K'), M: await t('bit-M'), D: (await t('decision-AND')).toLowerCase() };
  };
  let d = await open('hb0001v0:1');
  if (d.C !== '0' || d.K !== '0' || d.M !== '1' || !d.D.includes('route to quantum')) fail('region hb0001v0:1 detail wrong: ' + JSON.stringify(d));
  await page.keyboard.press('Escape');
  d = await open('hb0002v0:2');
  if (d.C !== '1' || d.M !== '0' || !d.D.includes('skip (classical)')) fail('region hb0002v0:2 detail wrong: ' + JSON.stringify(d));
  if (!(await page.locator('[data-testid="region-detail"]').innerText()).includes('0.07')) fail('detail does not show the threshold 0.07');
  await page.keyboard.press('Escape');

  await page.locator('[data-testid="tab-edge"]').evaluate((e) => e.click());
  await page.waitForTimeout(300);
  const body = await page.locator('body').innerText();
  if (!body.includes('hb0001v0:1')) fail('edge cases tab does not list the IND miss hb0001v0:1');

  await page.locator('[data-testid="tab-about"]').evaluate((e) => e.click());
  await page.waitForTimeout(300);
  if (!(await page.locator('body').innerText()).includes('AND(NOT C, OR(K, M))')) fail('about tab does not show the formula');

  await page.locator('[data-testid="upload-input"]').setInputFiles({ name: 'bad.csv', mimeType: 'text/csv', buffer: Buffer.from('mat_id,frag_id\n1,2\n') });
  await page.waitForSelector('[data-testid="upload-error"]:has-text("missing columns")', { timeout: 10000 });

  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator('[data-testid="tab-overview"]').evaluate((e) => e.click());
  await page.waitForTimeout(300);
  const sw = await page.evaluate(() => document.documentElement.scrollWidth);
  if (sw > 392) fail('horizontal page scroll at 390 px: scrollWidth ' + sw);
  if (errors.length) fail('console errors: ' + errors.join(' | '));
  await browser.close();
  console.log('UI smoke OK');
})().catch((e) => fail(String(e)));
