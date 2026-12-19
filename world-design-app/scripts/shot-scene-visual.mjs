import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';

const root = path.resolve(import.meta.dirname, '..');
const outDir = path.resolve(root, '..', 'SceneVisual-截图');
fs.mkdirSync(outDir, { recursive: true });
const subjects = ['matrix', 'physics', 'chemistry', 'history', 'programming', 'language'];
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
const errors = [];
page.on('console', (message) => { if (message.type() === 'error') errors.push(message.text()); });
page.on('pageerror', (error) => errors.push(String(error)));
const shots = [];
for (const key of subjects) {
  const record = { key };
  for (const [mode, suffix] of [['final', 'enter'], ['greybox', 'greybox-enter']]) {
    const query = mode === 'greybox' ? '&blockout=1' : '';
    const url = `http://127.0.0.1:8787/game/?spec=./specs/scene-${key}.json${query}`;
    await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
    await page.waitForTimeout(2200);
    const button = page.getByText('开始同步', { exact: false }).first();
    if (await button.count()) await button.click();
    else await page.keyboard.press('Enter');
    await page.waitForTimeout(2200);
    const file = path.join(outDir, `${mode}-${key}.png`);
    await page.screenshot({ path: file });
    record[mode] = file;
    const snapshot = await page.evaluate(() => {
      const hooks = window.__THREE_GAME_TEST_HOOKS__;
      return {
        phase: hooks?.getSnapshot?.().phase || null,
        gates: hooks?.getSnapshot?.().total || null,
        sceneChildren: window.__THREE_GAME_DIAGNOSTICS__?.scene?.children?.length || null,
      };
    }).catch(() => ({}));
    record[`${mode}Snapshot`] = snapshot;
  }
  shots.push(record);
  console.log(`[shot] ${key}`, JSON.stringify(record.finalSnapshot), JSON.stringify(record.greyboxSnapshot));
}
fs.writeFileSync(path.join(root, 'data/scene-visual-shots.json'), `${JSON.stringify({ generatedAt: new Date().toISOString(), errors: errors.slice(0, 20), shots }, null, 2)}\n`);
console.log('errors', errors.slice(0, 10));
await browser.close();
