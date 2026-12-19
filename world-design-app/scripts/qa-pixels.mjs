import { readFileSync, writeFileSync } from "node:fs";
import { PNG } from "pngjs";

const dir = "G:/组件测试/world-screenshots/ui";
const files = ["cpu-complete.png","biology-complete.png","history-complete.png","literature-complete.png","database-complete.png"];
const results = [];
for (const file of files) {
  const png = PNG.sync.read(readFileSync(`${dir}/${file}`));
  let visible = 0, dark = 0, sum = 0;
  const buckets = new Set();
  for (let i = 0; i < png.data.length; i += 4) {
    const r = png.data[i], g = png.data[i + 1], b = png.data[i + 2];
    const lum = Math.round(0.2126 * r + 0.7152 * g + 0.0722 * b);
    sum += lum;
    if (lum > 28) visible += 1; else dark += 1;
    if (lum > 90) buckets.add(`${r >> 5}-${g >> 5}-${b >> 5}`);
  }
  const total = png.width * png.height;
  results.push({ file, width: png.width, height: png.height, visiblePixels: visible, visibleRatio: Number((visible / total).toFixed(4)), darkPixels: dark, meanLuma: Number((sum / total).toFixed(1)), distinctBrightBuckets: buckets.size });
}
const out = { generatedAt: new Date().toISOString(), results };
writeFileSync(`${dir}/qa-pixels.json`, JSON.stringify(out, null, 2));
console.log(JSON.stringify(out, null, 2));