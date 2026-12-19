#!/usr/bin/env python3
import os, re, json, subprocess, hashlib, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from poly_fetch import parse

ROOT = '/Volumes/Untitled/组件测试/assets/incoming/polypizza'
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'
MODELS = [
    ('pX3YnfKa6Q', 'workbench-kenney', 'Workbench'),
    ('l7bDe7ak6j', 'cart-quaternius', 'Cart'),
    ('wUeoDKnFBF', 'pedestal-quaternius', 'Pedestal'),
    ('fSWYfMERNak', 'lab-equipment-mattbower', 'Lab Equipment'),
    ('atB26Z6BPd0', 'lab-blocks-doncarson', 'Blocks Lab Equipment'),
    ('6ij4nru_NPh', 'map-marker-chrisross', 'Map Marker'),
]

def curl(url, out, timeout=35, tries=3):
    cmd = ['curl', '-sL', '--compressed', '--max-time', str(timeout), '-A', UA,
           '-e', 'https://poly.pizza/', url, '-o', out, '-w', '%{http_code}']
    for i in range(tries):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.stdout.strip() == '200' and os.path.exists(out) and os.path.getsize(out) > 1024:
            return True
        time.sleep(1)
    return False

def job(mid, slug, title):
    d = os.path.join(ROOT, slug); os.makedirs(d, exist_ok=True)
    page = os.path.join(d, 'source-page.html')
    if not (os.path.exists(page) and os.path.getsize(page) > 5000):
        if not curl(f'https://poly.pizza/m/{mid}', page):
            return f'{slug}: page FAILED'
    html = open(page, encoding='utf-8', errors='ignore').read()
    meta = parse(html)
    meta.update({'polyId': mid, 'url': f'https://poly.pizza/m/{mid}', 'title': title})
    meta.pop('text', None)
    t = re.sub(r'<script[\s\S]*?</script>', '', html); t = re.sub(r'<[^>]+>', ' ', t); t = re.sub(r'\s+', ' ', t)
    m = re.search(r'•\s*(Public Domain \(CC0\)|Creative Commons Attribution[^•]*)', t)
    meta['license_visible'] = m.group(1) if m else None
    meta['glb_url'] = meta['glb_urls'][0] if meta['glb_urls'] else None
    gp = os.path.join(d, 'model.glb')
    if meta['glb_url'] and not (os.path.exists(gp) and os.path.getsize(gp) > 1024):
        if not curl(meta['glb_url'], gp, timeout=60):
            return f'{slug}: glb FAILED'
    if os.path.exists(gp):
        data = open(gp, 'rb').read()
        meta['glb_bytes'] = len(data); meta['glb_sha256'] = hashlib.sha256(data).hexdigest()
        meta['glb_magic'] = data[:4].decode('ascii', 'ignore')
    if meta['preview_urls']:
        prev = os.path.join(d, 'source-preview.jpg')
        if not (os.path.exists(prev) and os.path.getsize(prev) > 1024):
            curl(meta['preview_urls'][0], prev)
    json.dump(meta, open(os.path.join(d, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return f"{slug}: {meta.get('glb_bytes')} bytes, license={meta.get('license_visible')}"

with ThreadPoolExecutor(max_workers=3) as ex:
    for r in ex.map(lambda a: job(*a), MODELS):
        print(r, flush=True)
