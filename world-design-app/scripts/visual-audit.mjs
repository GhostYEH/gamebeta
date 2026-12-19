import fs from 'node:fs';
import path from 'node:path';
import { auditSceneVisual, VISUAL_HIERARCHY, ASSET_CLASSES } from '../lib/scene-visual.js';

const root = path.resolve(import.meta.dirname, '..');
const subjects = ['matrix', 'physics', 'chemistry', 'history', 'programming', 'language'];
const rows = [];
const allFailing = [];

for (const key of subjects) {
  const spec = JSON.parse(fs.readFileSync(path.join(root, 'public/game/specs', `scene-${key}.json`), 'utf8'));
  const scene = { ...spec.scene, title: spec.title };
  const audit = auditSceneVisual(scene);
  const visual = scene.composition?.layout?.visual ?? {};
  const counts = Object.fromEntries(ASSET_CLASSES.map((assetClass) => [
    assetClass.id,
    (scene.composition?.entities ?? []).filter((entity) => entity.category === assetClass.id && !entity.isFocal).length,
  ]));
  const budget = Object.fromEntries(VISUAL_HIERARCHY.map((layer) => [layer.id, layer.maxCount]));
  const themeUnique = new Set([visual.themeId]).size === 1;
  const hierarchyOk = (scene.composition?.entities ?? []).every((entity) => {
    if (entity.isFocal) return entity.visualPriority === 1;
    if (entity.category === 'interactive' || entity.category === 'feedback') return entity.visualPriority === 2;
    if (entity.category === 'educational') return entity.visualPriority === 3;
    if (entity.category === 'environment') return entity.visualPriority === 4;
    if (entity.category === 'decoration') return entity.visualPriority === 5;
    return true;
  });
  const countsOk = counts.educational <= 4 && counts.interactive <= 6 && counts.feedback <= 2 && counts.environment <= 2 && counts.decoration <= 2;
  const extraChecks = [
    { code: 'theme-identity', ok: themeUnique && Boolean(visual.themeId), detail: `theme=${visual.themeId}` },
    { code: 'layer-budget', ok: countsOk && hierarchyOk, detail: `educational=${counts.educational}/4, interactive=${counts.interactive}/6, feedback=${counts.feedback}/2, environment=${counts.environment}/2, decoration=${counts.decoration}/2` },
    { code: 'asset-classes', ok: ASSET_CLASSES.every((assetClass) => Array.isArray(visual.assetPlan?.[assetClass.id]?.assets)), detail: ASSET_CLASSES.map((c) => `${c.label}:${visual.assetPlan?.[c.id]?.assets?.length ?? 0}`).join(' / ') },
    { code: 'focal-safe-area', ok: (scene.composition?.layout?.focal?.position?.[1] ?? 0) + (scene.composition?.layout?.focal?.size?.[1] ?? 0) / 2 <= 3.1, detail: `focal top=${((scene.composition?.layout?.focal?.position?.[1] ?? 0) + (scene.composition?.layout?.focal?.size?.[1] ?? 0) / 2).toFixed(2)}m` },
  ];
  const checks = [...audit.checks, ...extraChecks];
  const failing = checks.filter((check) => !check.ok).map((check) => check.code);
  if (failing.length) allFailing.push({ subject: key, failing });
  rows.push({ subject: key, theme: visual.themeId, label: visual.label, grammar: scene.grammar, biome: scene.biome, arena: visual.arena, focalTitle: scene.composition?.focal?.title || '', counts, focal: scene.composition?.layout?.focal, text: audit.text, checks, failing });
  console.log(key, visual.themeId, failing.length ? `FAIL ${failing.join(',')}` : 'PASS', JSON.stringify(counts));
}

const report = {
  generatedAt: new Date().toISOString(),
  contract: 'scene-visual-audit/v1',
  hierarchy: VISUAL_HIERARCHY,
  assetClasses: ASSET_CLASSES,
  subjects: rows,
  summary: { total: rows.length, pass: rows.length - allFailing.length, fail: allFailing.length, failing: allFailing },
};
fs.writeFileSync(path.join(root, 'data/scene-visual-audit.json'), `${JSON.stringify(report, null, 2)}\n`);

console.log('wrote', path.join(root, 'data/scene-visual-audit.json'));
