import { chromium } from '/Volumes/Untitled/组件测试/world-design-app/node_modules/playwright/index.mjs';
import { readFile } from 'node:fs/promises';

const jobs = JSON.parse(await readFile(process.argv[2], 'utf8'));
const base = 'http://127.0.0.1:8912/assets/tools/render.html';
const browser = await chromium.launch({
  headless: true,
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args: ['--enable-webgl', '--ignore-gpu-blocklist', '--use-angle=metal'],
});
const page = await browser.newPage({ viewport: { width: 1024, height: 1024 }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.error('[pageerror]', e.message));
let ok = 0, fail = 0;
for (const job of jobs) {
  const size = job.size || 512;
  await page.setViewportSize({ width: size, height: size });
  const q = new URLSearchParams({
    model: encodeURI(job.model),
    size: String(size),
    yaw: String(job.yaw || 0),
    bg: job.bg || 'ivory',
  });
  await page.goto(`${base}?${q}`, { waitUntil: 'load' });
  try {
    await page.waitForFunction('window.__ready === true || document.body.dataset.error', null, { timeout: 30000 });
    const err = await page.evaluate(() => document.body.dataset.error || '');
    if (err) throw new Error(err);
    await page.screenshot({ path: job.out, type: 'png' });
    ok++;
  } catch (e) {
    console.error('[fail]', job.model, e.message);
    fail++;
  }
}
await browser.close();
console.log(JSON.stringify({ ok, fail }));
