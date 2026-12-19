import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const ROOT = normalize(join(fileURLToPath(new URL('.', import.meta.url)), '..'));
const PORT = 8899;

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.css': 'text/css; charset=utf-8',
  '.wasm': 'application/wasm',
};

const server = createServer(async (request, response) => {
  try {
    const url = new URL(request.url, `http://127.0.0.1:${PORT}`);
    const pathname = decodeURIComponent(url.pathname);
    const target = normalize(join(ROOT, pathname));
    if (!target.startsWith(ROOT)) {
      response.writeHead(403).end('forbidden');
      return;
    }
    const info = await stat(target);
    const file = info.isDirectory() ? join(target, 'index.html') : target;
    const body = await readFile(file);
    response.writeHead(200, { 'content-type': MIME[extname(file)] || 'application/octet-stream' });
    response.end(body);
  } catch {
    response.writeHead(404).end('not found');
  }
});

await new Promise((resolve) => server.listen(PORT, '127.0.0.1', resolve));

const manifest = JSON.parse(await readFile(join(ROOT, 'content/asset-kits.generated.json'), 'utf8'));
const grammars = [...new Set(manifest.filter((item) => item.kind === 'image').map((item) => item.id.replace('image.', '').replace('-backdrop', '')))];

const browser = await chromium.launch({
  headless: true,
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args: ['--enable-webgl', '--ignore-gpu-blocklist', '--use-angle=metal'],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
page.on('console', (message) => {
  if (message.type() === 'error') console.error('[page]', message.text());
});

const results = [];
for (const grammar of grammars) {
  const image = manifest.find((item) => item.id === `image.${grammar}-backdrop`);
  if (!image) continue;
  const target = join(ROOT, 'public', image.src.replace('/game/', 'game/'));
  await page.goto(`http://127.0.0.1:${PORT}/scripts/kit-render.html?grammar=${encodeURIComponent(grammar)}`, { waitUntil: 'load' });
  await page.waitForFunction('window.__ready === true', null, { timeout: 30_000 });
  const loaded = await page.evaluate('window.__loaded');
  await page.screenshot({ path: target, type: 'jpeg', quality: 90 });
  results.push({ grammar, image: target, loaded: loaded.length });
  console.log(`rendered ${grammar}: ${loaded.length} models -> ${target}`);
}

await browser.close();
server.close();
console.log(`done ${results.length} covers`);
