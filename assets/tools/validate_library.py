#!/usr/bin/env python3
"""End-to-end validation: every manifest entry must have real files, matching hash and license."""
import json, os, hashlib, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(os.path.join(ROOT, 'manifest/asset-manifest.json')))
MATS = json.load(open(os.path.join(ROOT, 'materials/manifest.json')))
errors = []
ids = set()
for a in M['assets']:
    if a['id'] in ids: errors.append(f"duplicate id {a['id']}")
    ids.add(a['id'])
    for key in ('glb', 'preview', 'thumbnail', 'metadata'):
        p = os.path.join(ROOT, a['files'][key])
        if not os.path.exists(p): errors.append(f"{a['id']} missing {key}: {p}")
    gp = os.path.join(ROOT, a['files']['glb'])
    if os.path.exists(gp):
        b = open(gp, 'rb').read()
        if b[:4] != b'glTF': errors.append(f"{a['id']} bad magic")
        if len(b) != a['integrity']['bytes']: errors.append(f"{a['id']} byte mismatch")
        if hashlib.sha256(b).hexdigest() != a['integrity']['sha256']: errors.append(f"{a['id']} sha mismatch")
    lp = os.path.join(ROOT, a['license']['file'])
    if not os.path.exists(lp): errors.append(f"{a['id']} missing license {lp}")
    if a['dimensions']['minY'] != 0: errors.append(f"{a['id']} minY != 0")
for m in MATS:
    for k, fn in m['maps'].items():
        p = os.path.join(ROOT, 'materials', m['id'], fn)
        if not os.path.exists(p): errors.append(f"material {m['id']} missing {k}")
        elif hashlib.sha256(open(p, 'rb').read()).hexdigest() != m['sha256'][k]: errors.append(f"material {m['id']} {k} sha mismatch")
print(json.dumps({'assets': len(M['assets']), 'materials': len(MATS), 'errors': len(errors), 'first': errors[:10]}, ensure_ascii=False, indent=1))
sys.exit(1 if errors else 0)
