import { chromium } from "../../world-design-app/node_modules/playwright/index.mjs";
import { writeFileSync, mkdirSync } from "node:fs";
import { resolve } from "node:path";

const BASE = "http://127.0.0.1:8777";
const OUT_DIR = resolve("integration/evidence");
mkdirSync(OUT_DIR, { recursive: true });

const TARGETS = [
  { name: "legacy-rank-basin", url: BASE + "/index.html" },
  { name: "physics-mechanics", url: BASE + "/index.html?world=world.physics.mechanics" },
  { name: "worlds-index", url: BASE + "/worlds.html" }
];

const browser = await chromium.launch({ headless: true, args: ["--use-gl=swiftshader", "--disable-gpu-sandbox"] });
const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const summary = [];

for (const target of TARGETS) {
  const page = await context.newPage();
  const logs = [];
  const errors = [];
  page.on("console", (msg) => {
    const line = `[${msg.type()}] ${msg.text()}`;
    logs.push(line);
    if (msg.type() === "error") errors.push(line);
  });
  page.on("pageerror", (err) => errors.push(`[pageerror] ${String(err)}`));
  try {
    await page.goto(target.url, { waitUntil: "load", timeout: 30000 });
    await page.waitForTimeout(11000);
    const shot = resolve(OUT_DIR, `${target.name}.png`);
    await page.screenshot({ path: shot, fullPage: false });
    const worldLines = logs.filter((l) => l.includes("WorldAdapter") || l.includes("mode=") || l.includes("outdoor ready") || l.includes("SaveClient"));
    summary.push({ name: target.name, url: target.url, screenshot: shot, errors, worldLines });
    console.log(`[shot] ${target.name} -> ${shot}`);
  } catch (err) {
    summary.push({ name: target.name, url: target.url, error: String(err), errors });
    console.error(`[shot-fail] ${target.name}: ${err.message}`);
  }
  await page.close();
}

await browser.close();
writeFileSync(resolve(OUT_DIR, "runtime-console-log.json"), JSON.stringify(summary, null, 2), "utf-8");
console.log("DONE");