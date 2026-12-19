import { chromium } from 'playwright';
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push(String(e)));
const url = 'http://127.0.0.1:8791/game/?spec=./specs/generated.island.workshop-log.5bf2b5f736cb28f6.json';
await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
await page.waitForTimeout(2800);
await page.screenshot({ path: '/Volumes/Untitled/组件测试/矩阵的秩-生成场景-启动.png' });

const btn = page.getByText('开始同步', { exact: false }).first();
if (await btn.count()) await btn.click(); else await page.keyboard.press('Enter');
await page.waitForTimeout(3000);
await page.screenshot({ path: '/Volumes/Untitled/组件测试/矩阵的秩-生成场景-进入.png' });

await page.keyboard.down('KeyW');
await page.waitForTimeout(1800);
await page.keyboard.up('KeyW');
await page.waitForTimeout(800);
await page.screenshot({ path: '/Volumes/Untitled/组件测试/矩阵的秩-生成场景-近景.png' });

await page.keyboard.down('KeyD');
await page.waitForTimeout(700);
await page.keyboard.up('KeyD');
await page.waitForTimeout(700);
await page.screenshot({ path: '/Volumes/Untitled/组件测试/矩阵的秩-生成场景-侧近景.png' });

const info = await page.evaluate(() => ({ view: document.body.dataset.view, text: (document.body.innerText||'').slice(0,900) }));
console.log(JSON.stringify({ info, errors: errors.slice(0,10) }, null, 2));
await browser.close();
