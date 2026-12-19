import { chromium } from 'playwright';
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push(String(e)));
const url = 'http://127.0.0.1:8790/game/?spec=./specs/generated.island.workshop-log.05d1f1096a877323.json';
await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
await page.waitForTimeout(2500);
await page.screenshot({ path: '/Volumes/Untitled/组件测试/矩阵的秩-第一岛-启动页.png' });

const btn = page.getByText('开始同步', { exact: false }).first();
if (await btn.count()) {
  await btn.click();
} else {
  await page.keyboard.press('Enter');
}
await page.waitForTimeout(2200);
await page.screenshot({ path: '/Volumes/Untitled/组件测试/矩阵的秩-第一岛-进入关卡.png' });

// move forward toward the relay gates
await page.keyboard.down('KeyW');
await page.waitForTimeout(1200);
await page.keyboard.up('KeyW');
await page.waitForTimeout(600);
await page.screenshot({ path: '/Volumes/Untitled/组件测试/矩阵的秩-第一岛-中继区.png' });

// strafe right for a different angle
await page.keyboard.down('KeyD');
await page.waitForTimeout(900);
await page.keyboard.up('KeyD');
await page.waitForTimeout(600);
await page.screenshot({ path: '/Volumes/Untitled/组件测试/矩阵的秩-第一岛-侧向视角.png' });

const info = await page.evaluate(() => ({ view: document.body.dataset.view, text: (document.body.innerText||'').slice(0,700) }));
console.log(JSON.stringify({ info, errors: errors.slice(0,8) }, null, 2));
await browser.close();
