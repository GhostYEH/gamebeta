#!/usr/bin/env python3
"""Merge spec + build checks + GLB container report into the asset manifest and per-asset sidecars."""
import json, os, hashlib, math
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(p): return json.load(open(os.path.join(ROOT, p)))
spec = load('spec/assets.json')
build = {os.path.basename(b['dst']): b for b in load('manifest/models-build.json')}
report = {r['file']: r for r in load('manifest/glb-report.json')}

PACK_SLUG = {
    'Building Kit': 'building-kit', 'Furniture Kit': 'furniture-kit', 'Factory Kit': 'factory-kit',
    'Space Station Kit': 'space-station-kit', 'Mini Shop': 'mini-shop', 'Nature Kit': 'nature-kit',
    'Platformer Kit': 'platformer-kit', 'Castle Kit': 'castle-kit', 'Fantasy Town Kit': 'fantasy-town-kit',
}

STYLE = {
    'name': 'Polished Stylized Isometric 2.5D',
    'qualityTier': 'Balanced Quality',
    'palette': OrderedDict([
        ('ivory', '#EADCC4'), ('ivoryLight', '#F7EFE0'), ('bone', '#D6C4A8'), ('cream', '#FFF6E4'),
        ('tealDark', '#18544F'), ('teal', '#288278'), ('tealLight', '#60A89D'), ('tealPale', '#98C8BE'),
        ('goldDark', '#8C501C'), ('gold', '#C67F2D'), ('goldLight', '#DEA552'),
        ('terracotta', '#B4654B'), ('slate', '#6F7B7B'), ('olive', '#8A8A4E'), ('mauve', '#9C7B8A'),
        ('warmGray', '#AFA68F'), ('warmGrayDark', '#7C7462'),
    ]),
    'materialRules': {
        'default': {'metallic': 0.0, 'roughness': 0.78},
        'metal': {'metallic': 0.35, 'roughness': 0.48},
        'woodAndCloth': {'metallic': 0.0, 'roughness': 0.72},
        'glass': {'metallic': 0.0, 'roughness': 0.12, 'alphaMode': 'BLEND', 'alpha': 0.66},
        'textureMaxSize': 1024,
        'note': 'Kenney palette textures are 512x512; they are embedded and never upscaled.',
    },
    'geometryRules': {
        'unit': 'meter', 'upAxis': 'Y', 'forwardAxis': '+Z',
        'origin': 'center-bottom (XZ centered, minY = 0)',
        'walls': 'length along X, front face +Z; doors/windows/arches share the wall plane',
        'stairs': 'ascend toward +Z',
        'silhouette': 'rounded low-poly, readable at 35.264 deg elevation',
    },
    'renderProfile': {
        'camera': 'orthographic isometric, azimuth 45 deg, elevation 35.264 deg',
        'toneMapping': 'ACESFilmic, exposure 0.94',
        'keyLight': 'warm 0xFFF0D6, intensity 2.9, from (5,9,6)',
        'fillLight': 'cool teal 0xBFE4DD, intensity 0.55',
        'rimLight': 'gold 0xFFC98A, intensity 0.5',
        'background': '#F7F2E7', 'ground': '#E6DDCC',
        'shadows': 'PCFSoft, opacity 0.26',
    },
    'biomeOverrides': {
        'default': 'ivory + teal + gold as specified',
        'lab': 'more teal_pale glass, cooler fill, keep gold as accent',
        'industrial': 'more warm_gray_dark and gold_dark, teal only on screens',
        'archive': 'more wood/gold, ivory walls, teal book spines',
    },
}

assets = []
for a in sorted(spec, key=lambda x: (x['group'], x['category'], x['slot'], x['id'])):
    fn = os.path.basename(a['dst'])
    b = build[fn]; r = report[fn]
    pack = a['source']['pack']
    if a['source']['site'] == 'Kenney':
        lic_file = f"licenses/kenney/{PACK_SLUG.get(pack, pack.lower().replace(' ', '-'))}-LICENSE.txt"
        lic_url = 'https://creativecommons.org/publicdomain/zero/1.0/'
    else:
        poly_slug = a['src'].split('polypizza/')[1].split('/')[0]
        lic_file = f"licenses/polypizza/{poly_slug}/LICENSE.txt"
        lic_url = 'https://creativecommons.org/publicdomain/zero/1.0/'
    size = [round(v, 3) for v in b['extents']]
    textures = []
    for im in r['images']:
        textures.append({
            'mimeType': im.get('mimeType'), 'size': im.get('size'), 'bytes': im.get('bytes'),
            'embedded': im.get('embedded', True), 'name': im.get('name'),
        })
    materials = []
    for m in r['materials']:
        materials.append({
            'name': m['name'], 'metallic': m['metallicFactor'], 'roughness': m['roughnessFactor'],
            'alphaMode': m['alphaMode'], 'doubleSided': m['doubleSided'],
            'baseColorTexture': m['baseColorTexture'] is not None,
        })
    entry = OrderedDict([
        ('id', a['id']), ('slug', a['slug']), ('name', a['label']),
        ('category', a['category']), ('group', a['group']), ('slot', a['slot']),
        ('purpose', a['purpose']), ('tags', a['tags']),
        ('source', OrderedDict([
            ('site', a['source']['site']), ('pack', pack), ('author', a['source']['author']),
            ('url', a['source']['url']), ('originalFile', a['src']),
            ('originalFormat', 'GLB' if a['src'].lower().endswith('.glb') else 'glTF/GLB'),
        ])),
        ('license', OrderedDict([
            ('spdx', 'CC0-1.0'), ('name', 'Creative Commons Zero 1.0 Universal'),
            ('url', lic_url), ('file', lic_file), ('attributionRequired', False),
        ])),
        ('files', OrderedDict([
            ('glb', a['dst'].replace('assets/', '', 1)),
            ('preview', f"previews/{a['slug']}.png"),
            ('thumbnail', f"thumbnails/{a['slug']}.jpg"),
            ('metadata', a['dst'].replace('assets/', '', 1).rsplit('.', 1)[0] + '.json'),
        ])),
        ('dimensions', OrderedDict([
            ('unit', 'm'), ('size', size),
            ('bounds', [[round(v, 3) for v in row] for row in b['bounds']]),
            ('minY', round(b['minY'], 3)), ('centerXZ', [round(v, 3) for v in b['centerXZ']]),
        ])),
        ('geometry', OrderedDict([
            ('triangles', r['triangles']), ('vertices', r['vertices']),
            ('meshes', r['meshes']), ('primitives', r['primitives']), ('nodes', r['nodes']),
        ])),
        ('materials', materials),
        ('textures', textures),
        ('integrity', OrderedDict([('bytes', r['bytes']), ('sha256', r['sha256']), ('glbVersion', r['version'])])),
        ('runtime', OrderedDict([
            ('scale', a['scale']), ('yawDeg', round(math.degrees(a['yaw']), 1)), ('doubleSided', a['doubleSided']),
            ('upAxis', 'Y'), ('forwardAxis', '+Z'), ('origin', 'center-bottom'),
        ])),
        ('lod', OrderedDict([
            ('generated', [{'level': 0, 'file': a['dst'].replace('assets/', '', 1), 'ratio': 1.0}]),
            ('planned', ['LOD1 50% triangles', 'LOD2 25% triangles']),
            ('note', 'All assets are under 1.3k triangles; LOD0 is already lightweight. Naming/extension point reserved.'),
        ])),
    ])
    assets.append(entry)
    # sidecar
    side = OrderedDict([
        ('id', entry['id']), ('name', entry['name']), ('category', entry['category']),
        ('group', entry['group']), ('slot', entry['slot']),
        ('source', entry['source']), ('license', entry['license']),
        ('files', entry['files']), ('dimensions', entry['dimensions']),
        ('geometry', entry['geometry']), ('textures', entry['textures']),
        ('runtime', entry['runtime']), ('lod', entry['lod']),
        ('styleProfile', 'manifest/style-profile.json'),
    ])
    with open(os.path.join(ROOT, entry['files']['metadata']), 'w') as f:
        json.dump(side, f, ensure_ascii=False, indent=1)

cat_counts = Counter(a['category'] for a in assets)
group_counts = Counter(a['group'] for a in assets)
total_bytes = sum(a['integrity']['bytes'] for a in assets)
total_tris = sum(a['geometry']['triangles'] for a in assets)
manifest = OrderedDict([
    ('schemaVersion', '1.0.0'),
    ('project', OrderedDict([
        ('name', '矩阵的秩 · 2.5D 知识岛'), ('library', '第一批 2.5D 游戏美术资产库'),
        ('style', 'Polished Stylized Isometric 2.5D'), ('qualityTier', 'Balanced Quality'),
        ('unit', 'meter'), ('engine', 'Three.js (browser)'),
    ])),
    ('generatedAt', '2026-12-06'),
    ('styleProfile', 'manifest/style-profile.json'),
    ('counts', OrderedDict([
        ('total', len(assets)),
        ('byCategory', dict(cat_counts)),
        ('byGroup', dict(group_counts)),
        ('trianglesTotal', total_tris),
        ('bytesTotal', total_bytes),
        ('sources', {'kenneyPacks': len({a['source']['pack'] for a in assets if a['source']['site'] == 'Kenney'}), 'polyPizzaModels': len({a['source']['pack'] for a in assets if a['source']['site'] == 'Poly Pizza'}), 'ambientCGMaterials': 6}),
    ])),
    ('validation', OrderedDict([
        ('glbMagicOK', sum(1 for a in assets if report[a['files']['glb'].split('/')[-1]]['magic'] == 'glTF')),
        ('externalImageURIs', sum(r['externalImageURIs'] for r in report.values())),
        ('embeddedTextureAssets', sum(1 for a in assets if any(t['embedded'] for t in a['textures']))),
        ('textureMaxSize', max((t['size'][0] for a in assets for t in a['textures'] if t['size']), default=0)),
        ('maxAssetBytes', max(a['integrity']['bytes'] for a in assets)),
        ('maxAssetTriangles', max(a['geometry']['triangles'] for a in assets)),
        ('uniqueSourceFiles', len({a['source']['originalFile'] for a in assets})),
        ('uniqueGlbHashes', len({a['integrity']['sha256'] for a in assets})),
    ])),
    ('assets', assets),
])
with open(os.path.join(ROOT, 'manifest/asset-manifest.json'), 'w') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=1)
with open(os.path.join(ROOT, 'manifest/style-profile.json'), 'w') as f:
    json.dump(STYLE, f, ensure_ascii=False, indent=1)

print(json.dumps(manifest['counts'], ensure_ascii=False, indent=1))
print(json.dumps(manifest['validation'], ensure_ascii=False, indent=1))
