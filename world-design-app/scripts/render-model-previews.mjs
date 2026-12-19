import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const ROOT = normalize(join(fileURLToPath(new URL('.', import.meta.url)), '..'));
const PORT = 8901;
const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.glb': 'model/gltf-binary',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.css': 'text/css; charset=utf-8',
};

const server = createServer(async (request, response) => {
  try {
    const url = new URL(request.url, `http://127.0.0.1:${PORT}`);
    const target = normalize(join(ROOT, decodeURIComponent(url.pathname)));
    if (!target.startsWith(ROOT)) return response.writeHead(403).end();
    const info = await stat(target);
    const file = info.isDirectory() ? join(target, 'index.html') : target;
    response.writeHead(200, { 'content-type': MIME[extname(file)] || 'application/octet-stream' });
    response.end(await readFile(file));
  } catch {
    response.writeHead(404).end();
  }
});
await new Promise((resolve) => server.listen(PORT, '127.0.0.1', resolve));

const manifest = JSON.parse(await readFile(join(ROOT, 'content/asset-kits.generated.json'), 'utf8'));
const models = manifest.filter((item) => item.kind === 'model');
const browser = await chromium.launch({
  headless: true,
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args: ['--enable-webgl', '--ignore-gpu-blocklist', '--use-angle=metal'],
});
const page = await browser.newPage({ viewport: { width: 640, height: 460 }, deviceScaleFactor: 1 });
page.on('pageerror', (error) => console.error('[pageerror]', error.message));

let done = 0;
for (const asset of models) {
  const target = join(ROOT, 'public', asset.previewSrc.replace('/game/', 'game/'));
  await page.goto(`http://127.0.0.1:${PORT}/scripts/model-render.html?model=${encodeURIComponent(asset.id)}`, { waitUntil: 'load' });
  await page.waitForFunction('window.__ready === true', null, { timeout: 20_000 });
  await page.screenshot({ path: target, type: 'png' });
  done += 1;
  if (done % 10 === 0) console.log(`rendered ${done}/${models.length}`);
}

await browser.close();
server.close();
console.log(`done ${done} model previews`);
