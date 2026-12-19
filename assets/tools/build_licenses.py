#!/usr/bin/env python3
"""Write per-source license evidence, licenses.json and LICENSES.md."""
import json, os
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(os.path.join(ROOT, 'manifest/asset-manifest.json')))
MATS = json.load(open(os.path.join(ROOT, 'materials/manifest.json')))

POLY = {
    'workbench-kenney': {
        'title': 'Workbench', 'author': 'Kenney', 'pack': 'Kenney Low Poly Furniture & Decor',
        'url': 'https://poly.pizza/m/pX3YnfKa6Q', 'polyId': 'pX3YnfKa6Q',
        'glb': 'https://static.poly.pizza/bdac0bfa-2f3d-4884-b276-fdddf0d4719e.glb',
    },
    'pedestal-quaternius': {
        'title': 'Pedestal', 'author': 'Quaternius', 'pack': 'Quaternius Low Poly Buildings',
        'url': 'https://poly.pizza/m/wUeoDKnFBF', 'polyId': 'wUeoDKnFBF',
        'glb': 'https://static.poly.pizza/cc5afa7b-86ed-44d0-9521-709ade03fda3.glb',
    },
}

for slug, p in POLY.items():
    d = os.path.join(ROOT, 'licenses/polypizza', slug)
    os.makedirs(d, exist_ok=True)
    txt = f"""ASSET LICENSE RECORD
=====================

Asset:    {p['title']}
Author:   {p['author']}
Pack:     {p['pack']}
Source:   Poly Pizza
Page:     {p['url']}
Model:    {p['glb']}
License:  Creative Commons Zero 1.0 Universal (Public Domain Dedication)
License:  https://creativecommons.org/publicdomain/zero/1.0/
Captured: 2026-12-06

The Poly Pizza model page was captured as page.html; the parsed metadata is in
meta.json. Both are retained in this folder as license/provenance evidence.

This model was imported into Blender-free tooling (trimesh), re-scaled,
re-oriented, re-materialed and re-exported as a self-contained GLB for the
project. The original license continues to apply to the derivative.
"""
    open(os.path.join(d, 'LICENSE.txt'), 'w').write(txt)

assets = []
for a in M['assets']:
    assets.append(OrderedDict([
        ('id', a['id']), ('file', a['files']['glb']), ('source', a['source']['site']),
        ('pack', a['source']['pack']), ('author', a['source']['author']),
        ('license', a['license']['spdx']), ('licenseFile', a['license']['file']),
        ('sourceUrl', a['source']['url']),
    ]))

lic = OrderedDict([
    ('policy', 'CC0-first. All approved models and materials are CC0 1.0. No CC-BY asset entered the approved set.'),
    ('capturedAt', '2026-12-06'),
    ('sources', [
        OrderedDict([('id', 'kenney'), ('name', 'Kenney'), ('url', 'https://kenney.nl/assets'),
                     ('license', 'CC0-1.0'), ('licenseFile', 'licenses/kenney/LICENSE-CC0.txt'),
                     ('packs', [
                         OrderedDict([('name', p), ('licenseFile', f'licenses/kenney/{p}-LICENSE.txt'),
                                      ('usedAssets', sum(1 for a in assets if a['pack'] == n))])
                         for p, n in [('building-kit', 'Building Kit'), ('furniture-kit', 'Furniture Kit'),
                                      ('factory-kit', 'Factory Kit'), ('space-station-kit', 'Space Station Kit'),
                                      ('mini-shop', 'Mini Shop'), ('nature-kit', 'Nature Kit')]
                     ])]),
        OrderedDict([('id', 'poly-pizza'), ('name', 'Poly Pizza'), ('url', 'https://poly.pizza'),
                     ('license', 'CC0-1.0 for the two used models'),
                     ('models', [OrderedDict([('slug', s), ('title', p['title']), ('author', p['author']),
                                              ('url', p['url']), ('licenseFile', f'licenses/polypizza/{s}/LICENSE.txt')])
                                 for s, p in POLY.items()])]),
        OrderedDict([('id', 'ambientcg'), ('name', 'ambientCG'), ('url', 'https://ambientcg.com'),
                     ('license', 'CC0-1.0'), ('licenseFile', 'licenses/ambientcg/LICENSE-CC0.txt'),
                     ('materials', [OrderedDict([('id', m['id']), ('file', f"materials/{m['id']}"),
                                                 ('sourceUrl', m['source']), ('license', 'CC0-1.0')]) for m in MATS])]),
    ]),
    ('assets', assets),
])
json.dump(lic, open(os.path.join(ROOT, 'licenses/licenses.json'), 'w'), ensure_ascii=False, indent=1)

lines = ['# 资产许可清单（Licenses）', '',
         '本资产库 54 件模型与 6 套材质 **全部为 CC0 1.0**。未采用任何 CC-BY / 付费 / 来历不明素材。', '',
         '| 来源 | 包 / 模型 | 许可 | 证据文件 |', '|---|---|---|---|']
for p, n in [('building-kit', 'Building Kit'), ('furniture-kit', 'Furniture Kit'), ('factory-kit', 'Factory Kit'),
             ('space-station-kit', 'Space Station Kit'), ('mini-shop', 'Mini Shop'), ('nature-kit', 'Nature Kit')]:
    cnt = sum(1 for a in assets if a['pack'] == n)
    lines.append(f'| Kenney | {n} | CC0-1.0 | `licenses/kenney/{p}-LICENSE.txt`（{cnt} 件） |')
for s, p in POLY.items():
    lines.append(f"| Poly Pizza | {p['title']} / {p['author']} | CC0-1.0 | `licenses/polypizza/{s}/LICENSE.txt` + `page.html` |")
lines.append('| ambientCG | 6 套 1K 材质 | CC0-1.0 | `licenses/ambientcg/LICENSE-CC0.txt` |')
lines += ['', '## 逐件许可', '', '| Asset ID | 来源 | 作者 | 许可 | 证据 |', '|---|---|---|---|---|']
for a in assets:
    lines.append(f"| `{a['id']}` | {a['source']} / {a['pack']} | {a['author']} | CC0-1.0 | `{a['licenseFile']}` |")
lines += ['', '## 署名建议（非强制）', '',
          'CC0 不要求署名。建议在项目 credits 中保留：', '',
          '- Kenney — https://kenney.nl', '- Quaternius — https://quaternius.com',
          '- ambientCG (Lennart Demes) — https://ambientcg.com', '- Poly Pizza 作为检索来源 — https://poly.pizza', '',
          '## 再分发注意', '',
          'CC0 允许商用、修改与再分发。保留本目录的许可原文与来源记录，便于后续审计；不要删除 `licenses/` 与各模型旁的 `.json` 元数据。', '']
open(os.path.join(ROOT, 'licenses/LICENSES.md'), 'w').write('\n'.join(lines))
print('assets', len(assets), 'materials', len(MATS))
