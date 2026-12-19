import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';

const root = path.resolve(import.meta.dirname, '..');
const outDir = path.resolve(root, '..', 'SceneDesign-截图');
fs.mkdirSync(outDir, { recursive: true });
const subjects = ['matrix', 'physics', 'chemistry', 'history', 'programming', 'language'];
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
const errors = [];
page.on('console', (message) => { if (message.type() === 'error') errors.push(message.text()); });
page.on('pageerror', (error) => errors.push(String(error)));
const shots = [];
for (const key of subjects) {
  const url = `http://127.0.0.1:8787/game/?spec=./specs/scene-${key}.json`;
  await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
  await page.waitForTimeout(3200);
  const startPath = path.join(outDir, `${key}-start.png`);
  await page.screenshot({ path: startPath });
  const button = page.getByText('开始同步', { exact: false }).first();
  if (await button.count()) await button.click();
  else await page.keyboard.press('Enter');
  await page.waitForTimeout(2800);
  const enterPath = path.join(outDir, `${key}-enter.png`);
  await page.screenshot({ path: enterPath });
  const snapshot = await page.evaluate(() => {
    const game = window.__KNOWLEDGE_GAME__;
    const hooks = window.__THREE_GAME_TEST_HOOKS__;
    return {
      title: document.title,
      heading: document.querySelector('#exercise-title')?.textContent?.trim() || '',
      objective: document.querySelector('#exercise-action')?.textContent?.trim() || '',
      phase: hooks?.getSnapshot?.().phase || game?.phase || null,
      gates: hooks?.getSnapshot?.().total || game?.gates?.length || null,
      sceneChildren: window.__THREE_GAME_DIAGNOSTICS__?.scene?.children?.length || null,
    };
  }).catch(() => ({}));
  shots.push({ key, start: startPath, enter: enterPath, snapshot });
  console.log(`[shot] ${key} ${JSON.stringify(snapshot)}`);
}
fs.writeFileSync(path.join(root, 'data/scene-design-shots.json'), `${JSON.stringify({ generatedAt: new Date().toISOString(), errors: errors.slice(0, 20), shots }, null, 2)}\n`);
console.log('errors', errors.slice(0, 10));
await browser.close();
