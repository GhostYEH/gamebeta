#!/usr/bin/env python3
"""Thumbnails, category contact sheets, palette card, material swatches."""
import json, os, math
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_CN = '/System/Library/Fonts/Hiragino Sans GB.ttc'
FONT_EN = '/System/Library/Fonts/Supplemental/Arial.ttf'

def font(path, size):
    try: return ImageFont.truetype(path, size)
    except Exception: return ImageFont.load_default()

spec = json.load(open(os.path.join(ROOT, 'spec/assets.json')))
spec.sort(key=lambda a: (a['group'], a['category'], a['slot'], a['id']))

# 1) 512 thumbnails
os.makedirs(os.path.join(ROOT, 'thumbnails'), exist_ok=True)
for a in spec:
    src = os.path.join(ROOT, 'previews', a['slug'] + '.png')
    dst = os.path.join(ROOT, 'thumbnails', a['slug'] + '.jpg')
    im = Image.open(src).convert('RGB')
    im.resize((512, 512), Image.LANCZOS).save(dst, quality=88)

# 2) category contact sheets
os.makedirs(os.path.join(ROOT, 'reports/sheets'), exist_ok=True)
groups = {}
for a in spec: groups.setdefault(a['category'], []).append(a)
for cat, items in groups.items():
    cols = 4; cell = 420; label = 34
    rows = math.ceil(len(items) / cols)
    sheet = Image.new('RGB', (cols*cell, rows*(cell+label)), (241,236,226))
    d = ImageDraw.Draw(sheet); f = font(FONT_EN, 17)
    for i, a in enumerate(items):
        im = Image.open(os.path.join(ROOT, 'previews', a['slug'] + '.png')).convert('RGB').resize((cell, cell), Image.LANCZOS)
        x = (i % cols)*cell; y = (i//cols)*(cell+label)
        sheet.paste(im, (x, y))
        d.text((x+10, y+cell+7), f"{a['id']}   {a['slot']}", fill=(45,45,45), font=f)
    sheet.save(os.path.join(ROOT, f'reports/sheets/{cat}.jpg'), quality=90)

# 3) palette card
PAL = [
 ('ivory','#EADCC4','温暖象牙白'),('ivory_light','#F7EFE0','象牙高光'),('bone','#D6C4A8','骨白'),
 ('cream','#FFF6E4','奶油白'),('teal_dark','#18544F','深青绿'),('teal','#288278','主青绿'),
 ('teal_light','#60A89D','浅青绿'),('teal_pale','#98C8BE','雾青绿'),('gold_dark','#8C501C','深橙金'),
 ('gold','#C67F2D','主橙金'),('gold_light','#DEA552','浅橙金'),('terracotta','#B4654B','陶土红'),
 ('slate','#6F7B7B','石板灰'),('olive','#8A8A4E','橄榄绿'),('mauve','#9C7B8A','灰紫'),
 ('warm_gray','#AFA68F','暖灰'),('warm_gray_dark','#7C7462','深暖灰')]
card = Image.new('RGB', (960, 560), (247,242,233)); d = ImageDraw.Draw(card)
d.text((40,28), 'MATRIX RANK · 2.5D ASSET PALETTE', fill=(55,50,42), font=font(FONT_EN, 26))
d.text((40,66), 'Polished Stylized Isometric / 温暖象牙白 · 青绿 · 橙金', fill=(110,100,86), font=font(FONT_CN, 18))
for i,(k,hx,cn) in enumerate(PAL):
    col = i % 6; row = i // 6
    x = 40 + col*150; y = 112 + row*140
    d.rectangle([x,y,x+128,y+86], fill=hx, outline=(60,55,48), width=1)
    d.text((x,y+94), hx, fill=(60,55,48), font=font(FONT_EN, 15))
    d.text((x,y+112), cn, fill=(90,82,70), font=font(FONT_CN, 14))
card.save(os.path.join(ROOT, 'reports/palette.png'))

# 4) material swatches (English labels, no CJK font dependency)
mats = json.load(open(os.path.join(ROOT, 'materials/manifest.json')))
for m in mats:
    p = os.path.join(ROOT, 'materials', m['id'], m['maps']['color'])
    im = Image.open(p).convert('RGB'); w,h = im.size; s = min(w,h)
    im = im.crop(((w-s)//2,(h-s)//2,(w+s)//2,(h+s)//2)).resize((512,512), Image.LANCZOS)
    canvas = Image.new('RGB', (512,556), (244,239,229)); canvas.paste(im,(0,0))
    dd = ImageDraw.Draw(canvas)
    dd.text((14,522), f"{m['id']}  ·  {m['labelEn']}  ·  CC0 1.0", fill=(60,55,48), font=font(FONT_EN, 15))
    canvas.save(os.path.join(ROOT, 'materials', m['id'], 'swatch.jpg'), quality=90)
print('thumbnails', len(spec), 'sheets', len(groups), 'palette ok', 'materials', len(mats))
