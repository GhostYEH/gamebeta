#!/usr/bin/env python3
"""Build render-batch jobs for all approved assets (yaw is already baked into each GLB)."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = json.load(open(os.path.join(ROOT, 'spec/assets.json')))
jobs = []
for a in sorted(spec, key=lambda x: (x['group'], x['category'], x['slot'], x['id'])):
    jobs.append({'model': a['dst'].replace('assets/', 'assets/', 1), 'out': f"assets/previews/{a['slug']}.png", 'size': 1024, 'yaw': 0})
json.dump(jobs, open(os.path.join(ROOT, 'manifest/render-jobs.json'), 'w'), ensure_ascii=False, indent=1)
print(len(jobs), 'jobs')
