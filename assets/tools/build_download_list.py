#!/usr/bin/env python3
"""Free asset acquisition list + rejected candidates, with hashes."""
import json, os, hashlib
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(os.path.join(ROOT, 'manifest/asset-manifest.json')))
MATS = json.load(open(os.path.join(ROOT, 'materials/manifest.json')))

def sha(p):
    b = open(os.path.join(ROOT, p), 'rb').read()
    return hashlib.sha256(b).hexdigest(), len(b)

def used(pack):
    return [a['id'] for a in M['assets'] if a['source']['pack'] == pack]

kenney = [
    ('building-kit', 'Building Kit', 'https://kenney.nl/assets/building-kit', 'used'),
    ('furniture-kit', 'Furniture Kit', 'https://kenney.nl/assets/furniture-kit', 'used'),
    ('factory-kit', 'Factory Kit', 'https://kenney.nl/assets/factory-kit', 'used'),
    ('space-station-kit', 'Space Station Kit', 'https://kenney.nl/assets/space-station-kit', 'used'),
    ('mini-shop', 'Mini Shop', 'https://kenney.nl/assets/mini-shop', 'used'),
    ('nature-kit', 'Nature Kit', 'https://kenney.nl/assets/nature-kit', 'used'),
    ('platformer-kit', 'Platformer Kit', 'https://kenney.nl/assets/platformer-kit', 'backup'),
    ('castle-kit', 'Castle Kit', 'https://kenney.nl/assets/castle-kit', 'backup'),
    ('fantasy-town-kit', 'Fantasy Town Kit', 'https://kenney.nl/assets/fantasy-town-kit', 'backup'),
]
entries = []
for slug, name, url, status in kenney:
    p = f'incoming/kenney/_packages/kenney_{slug}.zip'
    h, b = sha(p)
    ids = used(name)
    entries.append(OrderedDict([
        ('id', f'kenney-{slug}'), ('site', 'Kenney'), ('pack', name), ('url', url),
        ('license', 'CC0-1.0'), ('licenseFile', f'licenses/kenney/{slug}-LICENSE.txt'),
        ('format', 'ZIP archive (GLB / glTF, source also ships FBX/OBJ/DAE/STL)'),
        ('archive', p), ('bytes', b), ('sha256', h),
        ('acquired', 'local archive in 资源包/, verified 2026-12-06'),
        ('status', status), ('usedAssets', ids), ('usedCount', len(ids)),
    ]))

poly = [
    ('workbench-kenney', 'Workbench', 'Kenney', 'Kenney Low Poly Furniture & Decor', 'https://poly.pizza/m/pX3YnfKa6Q', 'used', 'furn.workbench-01', ''),
    ('pedestal-quaternius', 'Pedestal', 'Quaternius', 'Quaternius Low Poly Buildings', 'https://poly.pizza/m/wUeoDKnFBF', 'used', 'int.interactive-pedestal-01', ''),
    ('cart-quaternius', 'Cart', 'Quaternius', 'Quaternius Low Poly Buildings', 'https://poly.pizza/m/l7bDe7ak6j', 'rejected', '', '中世纪带篷马车，与工业/实验室场景风格不符；保留作来源记录。'),
    ('lab-equipment-mattbower', 'Lab Equipment', 'matt bower', 'Lab Equipment', 'https://poly.pizza/m/fSWYfMERNak', 'rejected', '', '页面许可 CC-BY；GLB 在 Three.js GLTFLoader 中报 Invalid typed array length，几何/缓冲损坏，未采用。'),
    ('lab-blocks-doncarson', 'Blocks Lab Equipment', 'Don Carson', 'Lab Equipment', 'https://poly.pizza/m/atB26Z6BPd0', 'rejected', '', '页面许可 CC-BY；GLB 缓冲损坏（Invalid typed array length），未采用。'),
    ('map-marker-chrisross', 'Map Marker', 'Chris Ross', 'Map Marker', 'https://poly.pizza/m/6ij4nru_NPh', 'rejected', '', '页面许可 CC-BY；GLB 缓冲损坏（Invalid typed array length），未采用。'),
]
for slug, title, author, pack, url, status, used_as, reason in poly:
    p = f'incoming/polypizza/{slug}/model.glb'
    h, b = sha(p)
    e = OrderedDict([
        ('id', f'poly-{slug}'), ('site', 'Poly Pizza'), ('title', title), ('author', author),
        ('pack', pack), ('url', url), ('license', 'CC0-1.0' if status == 'used' or slug == 'cart-quaternius' else 'CC-BY'),
        ('licenseFile', f'licenses/polypizza/{slug}/LICENSE.txt' if status == 'used' else f'incoming/polypizza/{slug}/source-page.html'),
        ('format', 'GLB'), ('file', p), ('bytes', b), ('sha256', h),
        ('acquired', 'downloaded 2026-12-06 via curl from static.poly.pizza'),
        ('status', status), ('usedAs', used_as), ('reason', reason),
    ])
    entries.append(e)

for m in MATS:
    p = f"incoming/ambientcg/_packages/{m['id']}_1K-JPG.zip"
    h, b = sha(p)
    entries.append(OrderedDict([
        ('id', f"ambientcg-{m['id']}"), ('site', 'ambientCG'), ('pack', m['id']),
        ('url', f"https://ambientcg.com/get?file={m['id']}_1K-JPG.zip"),
        ('sourcePage', m['source']), ('license', 'CC0-1.0'),
        ('licenseFile', 'licenses/ambientcg/LICENSE-CC0.txt'),
        ('format', 'ZIP archive (1K JPG: Color / Roughness / NormalGL / Displacement)'),
        ('archive', p), ('bytes', b), ('sha256', h),
        ('acquired', 'downloaded 2026-12-06'),
        ('status', 'used'), ('usedAs', f"materials/{m['id']}"),
    ]))

dl = OrderedDict([
    ('schemaVersion', '1.0.0'), ('generatedAt', '2026-12-06'),
    ('policy', 'CC0-first. Every approved asset is CC0 1.0. Download URLs, local archives, byte sizes and SHA-256 are recorded for audit.'),
    ('summary', OrderedDict([
        ('kenneyPacksDownloaded', 9), ('kenneyPacksUsed', 6), ('kenneyBackupPacks', 3),
        ('polyModelsDownloaded', 6), ('polyModelsUsed', 2), ('polyModelsRejected', 4),
        ('ambientCGMaterials', 6), ('approvedModels', M['counts']['total']),
    ])),
    ('entries', entries),
])
json.dump(dl, open(os.path.join(ROOT, 'manifest/download-list.json'), 'w'), ensure_ascii=False, indent=1)

lines = ['# 免费素材下载清单', '',
         '采集日期：2026-12-06。所有入选素材均为 **CC0 1.0**。下表同时记录已用、备选与淘汰项，便于复现和审计。', '',
         '## Kenney（CC0）', '', '| 包 | 来源 | 状态 | 使用件数 | 本地归档 |', '|---|---|---|---|---|']
for e in entries[:9]:
    st = {'used': '已用', 'backup': '已下载备选'}[e['status']]
    lines.append(f"| {e['pack']} | {e['url']} | {st} | {e['usedCount']} | `{e['archive']}` |")
lines += ['', '## Poly Pizza（逐件核实许可）', '', '| 模型 | 作者 | 许可 | 状态 | 页面 |', '|---|---|---|---|---|']
for e in entries[9:15]:
    st = {'used': '已用', 'rejected': '淘汰'}[e['status']]
    lines.append(f"| {e['title']} | {e['author']} | {e['license']} | {st} | {e['url']} |")
lines += ['', '## ambientCG（CC0 1K 材质）', '', '| 材质 | 来源页 | 状态 | 入库位置 |', '|---|---|---|---|']
for e in entries[15:]:
    lines.append(f"| {e['pack']} | {e['sourcePage']} | 已用 | `{e['usedAs']}` |")
lines += ['', '完整 URL、字节数与 SHA-256 见 `manifest/download-list.json`。', '']
open(os.path.join(ROOT, 'reports/download-list.md'), 'w').write('\n'.join(lines))

rej = OrderedDict([
    ('generatedAt', '2026-12-06'),
    ('policy', 'Candidates were rejected on actual GLB load tests, style match, silhouette at isometric view, or license. Name matching alone was never accepted.'),
    ('items', [
        OrderedDict([('id', 'poly-lab-equipment-mattbower'), ('name', 'Lab Equipment'), ('author', 'matt bower'),
                     ('source', 'https://poly.pizza/m/fSWYfMERNak'), ('license', 'CC-BY'),
                     ('stage', 'GLB load test'), ('reason', 'Three.js GLTFLoader 报 Invalid typed array length，几何/缓冲损坏；且为 CC-BY，需署名。')]),
        OrderedDict([('id', 'poly-lab-blocks-doncarson'), ('name', 'Blocks Lab Equipment'), ('author', 'Don Carson'),
                     ('source', 'https://poly.pizza/m/atB26Z6BPd0'), ('license', 'CC-BY'),
                     ('stage', 'GLB load test'), ('reason', 'GLB 缓冲损坏（Invalid typed array length），无法加载。')]),
        OrderedDict([('id', 'poly-map-marker-chrisross'), ('name', 'Map Marker'), ('author', 'Chris Ross'),
                     ('source', 'https://poly.pizza/m/6ij4nru_NPh'), ('license', 'CC-BY'),
                     ('stage', 'GLB load test'), ('reason', 'GLB 缓冲损坏（Invalid typed array length），无法验证几何。')]),
        OrderedDict([('id', 'poly-cart-quaternius'), ('name', 'Cart'), ('author', 'Quaternius'),
                     ('source', 'https://poly.pizza/m/l7bDe7ak6j'), ('license', 'CC0-1.0'),
                     ('stage', 'style review'), ('reason', '中世纪带篷马车，与工业/实验室 Biome 风格冲突；仅保留来源记录。')]),
        OrderedDict([('id', 'kenney-plant-bush'), ('name', 'plant_bush'), ('source', 'Kenney Nature Kit'),
                     ('license', 'CC0-1.0'), ('stage', 'isometric review'),
                     ('reason', '交叉平面叶片，在固定等距相机下像纸片。')]),
        OrderedDict([('id', 'kenney-stairs-center-open'), ('name', 'stairs-center / stairs-open'), ('source', 'Kenney Building Kit'),
                     ('license', 'CC0-1.0'), ('stage', 'silhouette review'),
                     ('reason', '台阶过浅，等距距离下辨识度弱；改用 stairs-closed。')]),
        OrderedDict([('id', 'kenney-screen-hanging-wide'), ('name', 'screen-hanging-wide'), ('source', 'Kenney Space Station Kit'),
                     ('license', 'CC0-1.0'), ('stage', 'orientation review'),
                     ('reason', '外壳背对默认相机，屏幕几乎不可见；改用 screen-panel-wide。')]),
        OrderedDict([('id', 'kenney-border'), ('name', 'border'), ('source', 'Kenney Platformer Kit'),
                     ('license', 'CC0-1.0'), ('stage', 'semantic review'),
                     ('reason', '低矮路缘，不是栏杆；改用 balcony-rail。')]),
        OrderedDict([('id', 'kenney-plating'), ('name', 'plating'), ('source', 'Kenney Space Station Kit'),
                     ('license', 'CC0-1.0'), ('stage', 'semantic review'),
                     ('reason', '竖立墙板，不是可行走平台；不用于 platform 槽位。')]),
    ]),
])
json.dump(rej, open(os.path.join(ROOT, 'manifest/rejected.json'), 'w'), ensure_ascii=False, indent=1)
print('entries', len(entries), 'rejected', len(rej['items']))
