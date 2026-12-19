import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';

const ROOT = '/Volumes/Untitled/组件测试';
const PORT = 8912;
const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json', '.bin': 'application/octet-stream',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp',
  '.css': 'text/css; charset=utf-8', '.ktx2': 'image/ktx2',
};
const server = createServer(async (request, response) => {
  try {
    const url = new URL(request.url, `http://127.0.0.1:${PORT}`);
    const target = normalize(join(ROOT, decodeURIComponent(url.pathname)));
    if (!target.startsWith(ROOT)) return response.writeHead(403).end();
    const info = await stat(target);
    const file = info.isDirectory() ? join(target, 'index.html') : target;
    response.writeHead(200, { 'content-type': MIME[extname(file).toLowerCase()] || 'application/octet-stream' });
    response.end(await readFile(file));
  } catch {
    response.writeHead(404).end();
  }
});
server.listen(PORT, '127.0.0.1', () => console.log(`serving ${ROOT} on ${PORT}`));
