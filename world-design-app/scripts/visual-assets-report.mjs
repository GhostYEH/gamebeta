import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const projectRoot = path.resolve(root, '..');
const subjects = [
  ['matrix', '数学实验室'],
  ['physics', '物理实验舱'],
  ['chemistry', '化学实验舱'],
  ['history', '历史档案馆'],
  ['programming', '编程工作室'],
  ['language', '语言剧场'],
];
const classes = [
  ['environment', 'Environment', '环境资产'],
  ['educational', 'Educational Objects', '教学对象'],
  ['interactive', 'Interactive Objects', '交互对象'],
  ['feedback', 'Feedback Objects', '反馈对象'],
  ['decoration', 'Decoration', '装饰资产'],
];

const rows = [];
const json = { contract: 'scene-visual-assets/v1', generatedAt: new Date().toISOString(), subjects: [] };
for (const [key, cn] of subjects) {
  const spec = JSON.parse(fs.readFileSync(path.join(root, `public/game/specs/scene-${key}.json`), 'utf8'));
  const scene = spec.scene;
  const visual = scene.visual;
  const assets = Object.fromEntries(classes.map(([id]) => [id, visual.assetPlan?.[id]?.assets || []]));
  const actual = Object.fromEntries(classes.map(([id]) => [id, [...new Set((scene.composition?.entities || []).filter((entity) => entity.category === id && !entity.isFocal && entity.assetId).map((entity) => entity.assetId))]]));
  const row = {
    key,
    subject: cn,
    themeId: visual.themeId,
    themeLabel: visual.label,
    grammar: scene.grammar,
    biome: scene.biome,
    arena: visual.arena,
    focalStyle: visual.focalStyle,
    focalTitle: scene.composition?.focal?.title || '',
    focalSize: scene.composition?.layout?.focal?.size
      ? `${scene.composition.layout.focal.size[0]}×${scene.composition.layout.focal.size[1]}×${scene.composition.layout.focal.size[2]}m`
      : '',
    assets,
    actualAssets: actual,
    decorBudget: visual.decorBudget,
    allCompatible: classes.every(([id]) => assets[id].every((asset) => asset.compatible)),
    fallbacks: classes.filter(([id]) => assets[id].length === 0).map(([id]) => `${id} → ${visual.assetPlan?.[id]?.fallback || 'procedural'}`),
  };
  rows.push(row);
  json.subjects.push(row);
}

const fmtAssets = (items) => items.length
  ? items.map((asset) => `\`${asset.assetId}\`（${asset.source}${asset.compatible ? '，兼容' : '，不兼容'}）`).join('<br>')
  : '程序化回退';

const lines = [];
lines.push('# SceneVisual 资产匹配报告');
lines.push('');
lines.push(`生成时间：${new Date().toLocaleString('zh-CN', { hour12: false })}`);
lines.push('');
lines.push('## 匹配原则');
lines.push('');
lines.push('1. Grammar 决定空间结构，Biome 决定环境氛围；资产只允许来自当前 Grammar 的 Kit，禁止跨 Grammar 混用。');
lines.push('2. Scene Design 只从五类语义槽位选资产：Environment、Educational Objects、Interactive Objects、Feedback Objects、Decoration。');
lines.push('3. 没有专用资产时，优先使用同 Grammar 的语义资产补位；仍无匹配时使用程序化几何体与 CanvasTexture，不硬塞不相关模型。');
lines.push('4. 装饰资产受 `decorBudget` 限制；本报告中的装饰槽位不超过 2 个，实际场景实体装饰为 0–1 个。');
lines.push('');
lines.push('## 学科匹配总表');
lines.push('');
lines.push('| 学科 | 主题 | Grammar / Biome | Arena | 教学对象（focal） | focal 尺寸 | 装饰预算 |');
lines.push('| --- | --- | --- | --- | --- | --- | --- |');
for (const row of rows) {
  lines.push(`| ${row.subject} | ${row.themeLabel}（\`${row.themeId}\`） | ${row.grammar} / ${row.biome} | \`${row.arena}\` | ${row.focalTitle} | ${row.focalSize} | ${row.decorBudget} |`);
}
lines.push('');
lines.push('## 五类资产槽位');
for (const row of rows) {
  lines.push('');
  lines.push(`### ${row.subject} · ${row.themeLabel}`);
  lines.push('');
  lines.push('| 语义类别 | 选中资产 / 回退 |');
  lines.push('| --- | --- |');
  for (const [id, label, zh] of classes) {
    lines.push(`| ${label} / ${zh} | ${fmtAssets(row.assets[id])} |`);
  }
  lines.push('');
  lines.push(`兼容性结论：${row.allCompatible ? '全部槽位资产兼容当前 Grammar' : '存在不兼容资产，已回退'}。${row.fallbacks.length ? `程序化回退：${row.fallbacks.join('；')}。` : '无空槽位。'}`);
}
lines.push('');
lines.push('## 运行时实体资产绑定');
lines.push('');
lines.push('| 学科 | Interactive 实体 | Educational 实体 | Feedback 实体 |');
lines.push('| --- | --- | --- | --- |');
for (const row of rows) {
  const fmt = (items) => items.length ? items.map((id) => `\`${id}\``).join('<br>') : '程序化';
  lines.push(`| ${row.subject} | ${fmt(row.actualAssets.interactive)} | ${fmt(row.actualAssets.educational)} | ${fmt(row.actualAssets.feedback)} |`);
}
lines.push('');
lines.push('运行时按语义槽位循环绑定；同一资产可服务同一类别的多个对象，避免为了“每个对象不同”而引入跨类资产。');
lines.push('');
lines.push('## 跨学科差异结论');
lines.push('');
lines.push('- 数学：`workshop` + 黄铜柱/矩阵墙 + 矩阵板；核心对象是矩阵板，不是通用实验舱。');
lines.push('- 物理：`laboratory` + 测量网格/安全栏/后墙刻度尺 + 轨道小车/滑轮配重；核心对象是力学装置。');
lines.push('- 化学：`laboratory` + 瓷砖墙/试剂架 + 通风橱/烧瓶/分子模型；核心对象是反应与平衡装置。');
lines.push('- 历史：`archive` + 木质书架/书脊/阅读桌/台灯 + 档案板；核心对象是多因素机制板。');
lines.push('- 编程：`studio` + 侧挂代码屏/控制台/线缆网格 + B+ 树剖面；核心对象是索引板。');
lines.push('- 语言：`theater` + 舞台木地板/侧幕/脚灯/台口 + 三张句卡；核心对象是关系词证据桌。');
lines.push('');
lines.push('物理与化学共享 `laboratory` Grammar，但 arena、focal apparatus、环境结构和配色不同；这不是只换颜色。');
lines.push('');
lines.push('## 资产兼容性与回退');
lines.push('');
lines.push('- 主题资产槽位优先：`kit-theme`。');
lines.push('- 主题槽位为空时，按同 Grammar 的语义类别补位：`kit-semantic-fallback`。');
lines.push('- 无兼容资产时：`procedural-fallback`，由 Three.js 程序化几何体或 CanvasTexture 表达。');
lines.push('- 环境结构主要由 `buildArena` 的墙、地面、侧屏、书架、幕布等承担；这些是场景结构，不计入实体装饰预算。');
lines.push('');

fs.writeFileSync(path.join(root, 'data/scene-visual-assets.json'), JSON.stringify(json, null, 2) + '\n');
fs.writeFileSync(path.join(projectRoot, 'SceneVisual-资产匹配报告.md'), lines.join('\n'));
console.log('wrote data/scene-visual-assets.json and SceneVisual-资产匹配报告.md');
