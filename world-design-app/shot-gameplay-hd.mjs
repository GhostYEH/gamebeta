import { chromium } from 'playwright';
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push(String(e)));
const url = 'http://127.0.0.1:8790/game/?spec=./specs/generated.island.workshop-log.05d1f1096a877323.json';
await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
await page.waitForTimeout(2200);
await page.getByText('开始同步', { exact: false }).first().click();
await page.waitForTimeout(1800);
// move to the left gate: forward then left
await page.keyboard.down('KeyW'); await page.waitForTimeout(700); await page.keyboard.up('KeyW');
await page.keyboard.down('KeyA'); await page.waitForTimeout(950); await page.keyboard.up('KeyA');
await page.waitForTimeout(900);
await page.screenshot({ path: '/Volumes/Untitled/组件测试/矩阵的秩-第一岛-高清游玩图.png' });
const info = await page.evaluate(() => ({ view: document.body.dataset.view, text: (document.body.innerText||'').slice(0,900) }));
console.log(JSON.stringify({ info, errors: errors.slice(0,8) }, null, 2));
await browser.close();
