import { chromium } from 'playwright';
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push(String(e)));
const url = 'http://127.0.0.1:8790/game/?spec=./specs/generated.island.workshop-log.05d1f1096a877323.json';
await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
await page.waitForTimeout(3500);
const info = await page.evaluate(() => ({
  view: document.body.dataset.view,
  title: document.title,
  text: (document.body.innerText || '').slice(0, 500)
}));
await page.screenshot({ path: '/Volumes/Untitled/组件测试/矩阵的秩-第一岛-2.5D.png', fullPage: false });
console.log(JSON.stringify({ info, errors: errors.slice(0, 8) }, null, 2));
await browser.close();
