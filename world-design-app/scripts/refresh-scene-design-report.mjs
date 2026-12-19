import fs from 'node:fs';
import path from 'node:path';
import { validateSceneDesign, describeSceneDesign } from '../lib/scene-design.js';

const root = path.resolve(import.meta.dirname, '..');
const subjects = [
  { key: 'matrix', dir: 'matrix-row-ops' },
  { key: 'physics', dir: 'newton-laws' },
  { key: 'chemistry', dir: 'chemical-reaction' },
  { key: 'history', dir: 'history-causality' },
  { key: 'programming', dir: 'programming-btree' },
  { key: 'language', dir: 'english-grammar' },
];
const rows = [];
const failures = [];
for (const subject of subjects) {
  const design = JSON.parse(fs.readFileSync(path.join(root, 'data/scene-design-tests', subject.dir, 'design.json'), 'utf8'));
  const learningDesign = JSON.parse(fs.readFileSync(path.join(root, 'data/learning-design-tests', subject.dir, 'design.json'), 'utf8'));
  const gameDesign = JSON.parse(fs.readFileSync(path.join(root, 'data/game-design-tests', subject.dir, 'design.json'), 'utf8'));
  const validation = validateSceneDesign(design, { design: learningDesign, gameDesign });
  const summary = describeSceneDesign(design);
  const previous = (() => {
    try { return JSON.parse(fs.readFileSync(path.join(root, 'data/scene-design-tests', subject.dir, 'result.json'), 'utf8')); } catch { return {}; }
  })();
  const result = {
    sceneDesignId: design.sceneDesignId,
    grammar: design.grammar,
    biome: design.biome,
    focal: design.focal.kind,
    focalTitle: design.focal.title,
    generationMode: design.provenance.generationMode,
    model: design.provenance.model,
    quality: (JSON.parse(fs.readFileSync(path.join(root, 'data/scene-design-tests', subject.dir, 'audit.json'), 'utf8')).status || validation.status),
    validation: validation.status,
    counts: summary.counts,
    blockout: design.blockout.assetAssembly,
    route: summary.route,
    elapsedMs: previous.elapsedMs ?? 0,
  };
  fs.writeFileSync(path.join(root, 'data/scene-design-tests', subject.dir, 'result.json'), `${JSON.stringify(result, null, 2)}\n`);
  const errors = validation.errors || [];
  if (errors.length) failures.push(`${subject.key}：${errors.length} 个阻断错误`);
  if (design.provenance.generationMode !== 'llm') failures.push(`${subject.key}：${design.provenance.generationMode}`);
  rows.push({
    key: subject.key,
    label: subject.key,
    sceneDesignId: design.sceneDesignId,
    learningDesignId: learningDesign.designId,
    gameDesignId: gameDesign.gameDesignId,
    grammar: design.grammar,
    biome: design.biome,
    focalKind: design.focal.kind,
    focalTitle: design.focal.title,
    generationMode: design.provenance.generationMode,
    quality: result.quality,
    validation: validation.status,
    errors,
    warnings: validation.warnings,
    entities: design.entities.length,
    props: design.props.length,
    assets: design.assets.length,
    ambientEntities: design.ambientEntities.length,
    tasksBound: design.taskBindings.length,
    blockout: design.blockout.assetAssembly,
    blockoutChecks: design.blockout.checks.length,
    elapsedMs: result.elapsedMs,
  });
}
const signatures = new Set(rows.map((row) => `${row.grammar}|${row.biome}|${row.focalKind}`));
const report = {
  generatedAt: new Date().toISOString(),
  total: rows.length,
  passed: rows.filter((row) => row.errors.length === 0 && row.generationMode === 'llm').length,
  failed: rows.filter((row) => row.errors.length || row.generationMode !== 'llm').length,
  uniqueSceneSignatures: signatures.size,
  failures,
  rows,
};
fs.writeFileSync(path.join(root, 'data/scene-design-test-report.json'), `${JSON.stringify(report, null, 2)}\n`);
console.log(`report ${report.passed}/${report.total} pass, signatures=${signatures.size}, failures=${failures.length}`);
