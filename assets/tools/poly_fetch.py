#!/usr/bin/env python3
"""Fetch Poly Pizza model pages / GLB files via curl with retries."""
import re, os, sys, json, subprocess, hashlib, urllib.parse, time

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'

def curl(url, out=None, tries=5, timeout=60):
    cmd = ['curl', '-sL', '--compressed', '--retry', '2', '--retry-all-errors',
           '--max-time', str(timeout), '-A', UA, '-e', 'https://poly.pizza/', url]
    if out:
        cmd += ['-o', out, '-w', '%{http_code}']
    last = ''
    for i in range(tries):
        r = subprocess.run(cmd, capture_output=True, text=True)
        code = r.stdout.strip()
        if out:
            ok = code == '200' and os.path.exists(out) and os.path.getsize(out) > 1024
        else:
            ok = code == '200' and len(r.stdout) > 1024
        if ok:
            return r.stdout if not out else code
        last = code
        time.sleep(2 + i * 1.5)
    raise RuntimeError(f'curl failed {url} code={last}')

def text_of(html):
    t = re.sub(r'<script[\s\S]*?</script>', '', html)
    t = re.sub(r'<style[\s\S]*?</style>', '', t)
    t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()

def parse(html):
    title = re.search(r'<title>([^<]+)</title>', html)
    title = title.group(1).replace(' - Free 3D Model', '').replace(' - Poly Pizza', '').strip() if title else '?'
    glbs = sorted(set(re.findall(r'https://static\.poly\.pizza/[^"\'&<> ]+\.glb', html)))
    previews = sorted(set(re.findall(r'https://static\.poly\.pizza/[^"\'&<> ]+\.(?:webp|jpg|png)', html)))
    t = text_of(html)
    lic = re.search(r'(Public Domain \(CC0\)|CC0 1\.0|CC-BY[^ ]*|CC BY[^ ]*)', t)
    creator = re.search(r'By ([^-]+?) - Poly Pizza', html)
    pack = re.search(r'(?:Download|Like|List)\s+([^#]{2,80}?)\s+#', t)
    tags = re.findall(r'(#[A-Za-z0-9_\-]+)', t)[:8]
    date = re.search(r'([A-Z][a-z]{2} \d{1,2}, \d{4}) •', t)
    fmt = re.search(r'•\s*([A-Z/ ]+format)\s*•', t)
    return {
        'title': title,
        'creator': creator.group(1).strip() if creator else None,
        'license_text': lic.group(1) if lic else None,
        'pack': pack.group(1).strip() if pack else None,
        'tags': tags,
        'date': date.group(1) if date else None,
        'format': fmt.group(1).strip() if fmt else None,
        'glb_urls': glbs,
        'preview_urls': previews,
        'text': t[:800],
    }

def slugify(s):
    s = re.sub(r'[^a-zA-Z0-9]+', '-', s).strip('-').lower()
    return s

if __name__ == '__main__':
    for arg in sys.argv[1:]:
        mid = arg.rstrip('/').split('/')[-1]
        url = arg if arg.startswith('http') else f'https://poly.pizza/m/{mid}'
        path = f'/tmp/poly_{mid}.html'
        curl(url, path)
        html = open(path, encoding='utf-8', errors='ignore').read()
        meta = parse(html)
        meta['url'] = url; meta['id'] = mid
        meta.pop('text', None)
        print(json.dumps(meta, ensure_ascii=False, indent=1))
