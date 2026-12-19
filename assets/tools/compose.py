"""Package previews, thumbnails, contact sheets and the scale board."""
import os, json, math
from PIL import Image, ImageDraw, ImageFont

PROJ = r"G:\组件测试"
WS = r"C:\Users\ASUS\AppData\Local\DoubaoWork\User Data\Profile 5\.doubaowork\agent_mode\workspace\.sessions\38458569480148482\agents\m_0cwG6svWywk"
SRC = os.path.join(WS, "out", "final")
A = os.path.join(PROJ, "assets")
BG = (179, 173, 160)
FONT = r"C:\Windows\Fonts\msyh.ttc"

man = json.load(open(os.path.join(A, "manifest", "asset-manifest-v2.json"), encoding="utf-8"))


def load_alpha(path):
    im = Image.open(path).convert("RGB")
    px = im.load()
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    mp = mask.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if abs(r - BG[0]) + abs(g - BG[1]) + abs(b - BG[2]) > 14:
                mp[x, y] = 255
    out = im.convert("RGBA")
    out.putalpha(mask)
    return out


def ppu_of(asset, h):
    s = asset["boundingBox"]["size"]
    radius = max(0.5 * math.sqrt(s[0] ** 2 + s[1] ** 2 + s[2] ** 2), 0.4)
    return h / (2.15 * radius)


cache = {}


def sprite(asset, target_ppu):
    src = os.path.join(SRC, asset["assetId"] + ".png")
    if asset["assetId"] not in cache:
        cache[asset["assetId"]] = load_alpha(src)
    im = cache[asset["assetId"]]
    h = im.size[1]
    f = target_ppu / ppu_of(asset, h)
    nw, nh = max(1, int(im.size[0] * f)), max(1, int(im.size[1] * f))
    return im.resize((nw, nh), Image.LANCZOS), f, h


def scale_board(ids, out_path, canvas=(1600, 800), ground_y=640, start_x=120, gap=40, target_ppu=150):
    cv = Image.new("RGB", canvas, BG)
    d = ImageDraw.Draw(cv)
    by_id = {a["assetId"]: a for a in man["assets"]}
    x = start_x
    for i in ids:
        a = by_id[i]
        im, f, h = sprite(a, target_ppu)
        size = a["boundingBox"]["size"]
        ground_in_img = h / 2 + (size[1] / 2) * ppu_of(a, h)
        gy = ground_in_img * f
        cv.paste(im, (int(x), int(ground_y - gy)), im)
        d.text((x, ground_y + 12), f'{a["assetId"]}  {size[1]:.2f} m', fill=(70, 66, 58), font=ImageFont.truetype(FONT, 22))
        x += im.size[0] + gap
    # 1 m ruler
    d.line([(start_x, ground_y + 60), (start_x + target_ppu, ground_y + 60)], fill=(70, 66, 58), width=4)
    d.text((start_x, ground_y + 66), "1 m", fill=(70, 66, 58), font=ImageFont.truetype(FONT, 22))
    cv.save(out_path, quality=92)


def sheet(assets, out_path, cols=5, cell=300, title=""):
    rows = (len(assets) + cols - 1) // cols
    pad, bar = 10, 34
    W = cols * (cell + pad) + pad
    H = rows * (cell + bar + pad) + pad + (46 if title else 0)
    cv = Image.new("RGB", (W, H), (246, 244, 238))
    d = ImageDraw.Draw(cv)
    fnt = ImageFont.truetype(FONT, 18)
    fnt_t = ImageFont.truetype(FONT, 30)
    if title:
        d.text((pad + 4, 8), title, fill=(40, 40, 40), font=fnt_t)
    y0 = 46 if title else 0
    for k, a in enumerate(assets):
        r, c = divmod(k, cols)
        x = pad + c * (cell + pad)
        y = y0 + pad + r * (cell + bar + pad)
        src = os.path.join(SRC, a["assetId"] + ".png")
        im = load_alpha(src)
        im.thumbnail((cell, cell), Image.LANCZOS)
        bgc = Image.new("RGB", (cell, cell), (232, 229, 220))
        bgc.paste(im, ((cell - im.size[0]) // 2, (cell - im.size[1]) // 2), im)
        cv.paste(bgc, (x, y))
        d.text((x + 2, y + cell + 6), a["assetId"], fill=(60, 60, 60), font=fnt)
    cv.save(out_path, quality=90)


def main():
    by_cat = {}
    for a in man["assets"]:
        by_cat.setdefault(a["assetType"], []).append(a)
    for cat, items in by_cat.items():
        pdir = os.path.join(A, "previews", cat)
        tdir = os.path.join(A, "thumbnails", cat)
        os.makedirs(pdir, exist_ok=True)
        os.makedirs(tdir, exist_ok=True)
        for a in items:
            src = os.path.join(SRC, a["assetId"] + ".png")
            im = load_alpha(src)
            big = Image.new("RGB", im.size, (232, 229, 220))
            big.paste(im, (0, 0), im)
            big.resize((512, 512), Image.LANCZOS).save(os.path.join(pdir, a["assetId"] + ".png"))
            big.resize((256, 256), Image.LANCZOS).save(os.path.join(tdir, a["assetId"] + ".jpg"), quality=88)
    sdir = os.path.join(A, "reports", "sheets")
    os.makedirs(sdir, exist_ok=True)
    names = {"prop-module": "environment", "terrain/prop": "nature", "furniture": "furniture",
             "equipment": "equipment", "interactive": "interactive", "decoration": "decoration",
             "building-prefab": "architecture", "character": "characters"}
    for cat, items in by_cat.items():
        if cat == "character":
            continue
        sheet(items, os.path.join(sdir, names.get(cat, cat) + ".jpg"), 5, 300,
              f"{names.get(cat, cat)} · {len(items)} 件")
    chars = by_cat.get("character", [])
    sheet(chars, os.path.join(sdir, "characters.jpg"), 3, 360, "characters · 6 NPC（骨骼 + 10 段动画）")
    # overview: a slice of everything
    picks = ["arch.library-01", "arch.tower-01", "nat-tree-oak", "nat.grass", "nat-rock-a",
             "furn.bookshelf-01", "furn.chair-01", "eq.lab-equipment-02", "eq.computer-terminal-01",
             "int.holographic-projector-01", "deco.plant-01", "char.student-01"]
    by_id = {a["assetId"]: a for a in man["assets"]}
    sel = [by_id[i] for i in picks if i in by_id]
    if sel:
        sheet(sel, os.path.join(sdir, "overview.jpg"), 4, 360, "统一风格总览（Godot 4.7.2 Compatibility 实机渲染）")
    # scale board
    scale_board(["arch.house-01", "char.student-01", "char.teacher-01", "char.shopkeeper-01"],
                os.path.join(A, "reports", "sheets", "proportion.jpg"))
    scale_board(["nat-tree-oak", "nat-bush-large", "furn-bench", "eq.lab-equipment-02"],
                os.path.join(A, "reports", "sheets", "proportion-props.jpg"))
    print("done", {k: len(v) for k, v in by_cat.items()})


if __name__ == "__main__":
    main()


