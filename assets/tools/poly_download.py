#!/usr/bin/env python3
import os, re, json, subprocess, hashlib, sys
sys.path.insert(0, os.path.dirname(__file__))
from poly_fetch import curl, parse, slugify

ROOT = '/Volumes/Untitled/组件测试/assets/incoming/polypizza'
MODELS = [
    ('pX3YnfKa6Q', 'workbench-kenney'),
    ('l7bDe7ak6j', 'cart-quaternius'),
    ('wUeoDKnFBF', 'pedestal-quaternius'),
    ('fSWYfMERNak', 'lab-equipment-mattbower'),
    ('atB26Z6BPd0', 'lab-blocks-doncarson'),
    ('6ij4nru_NPh', 'map-marker-chrisross'),
]

for mid, slug in MODELS:
    d = os.path.join(ROOT, slug)
    os.makedirs(d, exist_ok=True)
    page = os.path.join(d, 'source-page.html')
    curl(f'https://poly.pizza/m/{mid}', page)
    html = open(page, encoding='utf-8', errors='ignore').read()
    meta = parse(html)
    meta['polyId'] = mid
    meta['url'] = f'https://poly.pizza/m/{mid}'
    title = re.search(r'<h1[^>]*>([^<]+)</h1>', html)
    if title:
        meta['title'] = title.group(1).strip()
    # exact license phrase from visible text
    t = meta.pop('text', '')
    meta['license_visible'] = re.search(r'•\s*(Public Domain \(CC0\)|Creative Commons Attribution[^•]*)', t).group(1) if re.search(r'•\s*(Public Domain \(CC0\)|Creative Commons Attribution[^•]*)', t) else None
    meta['glb_url'] = meta['glb_urls'][0] if meta['glb_urls'] else None
    glb_path = os.path.join(d, 'model.glb')
    if meta['glb_url']:
        curl(meta['glb_url'], glb_path)
        data = open(glb_path, 'rb').read()
        meta['glb_bytes'] = len(data)
        meta['glb_sha256'] = hashlib.sha256(data).hexdigest()
        meta['glb_magic'] = data[:4].decode('ascii', 'ignore')
    if meta['preview_urls']:
        prev = os.path.join(d, 'source-preview.jpg')
        try:
            curl(meta['preview_urls'][0], prev)
            meta['source_preview'] = 'source-preview.jpg'
        except Exception as e:
            print('preview fail', slug, e)
    with open(os.path.join(d, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print(slug, meta.get('title'), meta.get('creator'), meta.get('license_visible'), meta.get('glb_bytes'))
