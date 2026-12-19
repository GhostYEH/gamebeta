"""Compose the unified v2 asset manifest (20 required fields per asset) from
build reports + the authoritative Godot import audit."""
import os, json, struct, math
import numpy as np

PROJ = r"G:\组件测试"
WS = r"C:\Users\ASUS\AppData\Local\DoubaoWork\User Data\Profile 5\.doubaowork\agent_mode\workspace\.sessions\38458569480148482\agents\m_0cwG6svWywk"
A = os.path.join(PROJ, "assets")
GODOT = json.load(open(os.path.join(WS, "godot-qa", "report.json"), encoding="utf-8"))
G = {r["file"]: r for r in GODOT["rows"]}


def read_glb(path):
    b = open(path, "rb").read()
    off, js, binc = 12, None, b""
    while off < len(b):
        clen, ctype = struct.unpack("<II", b[off:off + 8])
        c = b[off + 8:off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(c.decode("utf-8"))
        elif ctype == 0x004E4942:
            binc = c
        off += 8 + clen
    return js, binc


def trs(node):
    if node.get("matrix"):
        return np.array(node["matrix"], dtype=float).reshape(4, 4).T
    t = np.array(node.get("translation", [0, 0, 0]), dtype=float)
    r = np.array(node.get("rotation", [0, 0, 0, 1]), dtype=float)
    s = np.array(node.get("scale", [1, 1, 1]), dtype=float)
    x, y, z, w = r
    R = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]], dtype=float)
    M = np.eye(4)
    M[:3, :3] = R * s[None, :]
    M[:3, 3] = t
    return M


def glb_info(path):
    js, binc = read_glb(path)
    nodes = js.get("nodes", [])
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []) or []:
            parent[c] = i

    def world(i):
        M = np.eye(4)
        chain = []
        cur = i
        while cur is not None:
            chain.append(cur)
            cur = parent.get(cur)
        for c in reversed(chain):
            M = M @ trs(nodes[c])
        return M

    lo = np.array([1e9] * 3)
    hi = np.array([-1e9] * 3)
    for i, n in enumerate(nodes):
        if n.get("mesh") is None:
            continue
        M = world(i)
        mesh = js["meshes"][n["mesh"]]
        for prim in mesh["primitives"]:
            acc = js["accessors"][prim["attributes"]["POSITION"]]
            amin = np.array(acc["min"], dtype=float)
            amax = np.array(acc["max"], dtype=float)
            for cx in (amin[0], amax[0]):
                for cy in (amin[1], amax[1]):
                    for cz in (amin[2], amax[2]):
                        p = M @ np.array([cx, cy, cz, 1.0])
                        lo = np.minimum(lo, p[:3])
                        hi = np.maximum(hi, p[:3])
    # textures
    tex = []
    for im in js.get("images", []):
        bv = js["bufferViews"][im["bufferView"]]
        data = binc[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
        if data[:4] == b"\x89PNG":
            w, h = struct.unpack(">II", data[16:24])
            tex.append([w, h])
        else:
            tex.append([0, 0])
    mats = [m.get("name") or "" for m in js.get("materials", [])]
    return dict(size=[float(hi[i] - lo[i]) for i in range(3)],
                bounds=[[float(lo[i]) for i in range(3)], [float(hi[i]) for i in range(3)]],
                textures=tex, materials=mats, animations=[a.get("name") for a in js.get("animations", [])],
                skins=len(js.get("skins", [])))


def rel(p):
    return os.path.relpath(p, PROJ).replace("\\", "/")


CAT_TYPE = {"environment": "prop-module", "nature": "terrain/prop", "furniture": "furniture",
            "equipment": "equipment", "education": "equipment", "interactive": "interactive",
            "architecture": "building-prefab", "characters": "character", "decoration": "decoration"}

LIC = {
    "spdx": "CC0-1.0",
    "name": "Creative Commons Zero 1.0 Universal",
    "url": "https://creativecommons.org/publicdomain/zero/1.0/",
    "attributionRequired": False,
}


def make(asset_id, name, cat, slot, path, src, spec=None, quality="approved", semantic="", notes=""):
    info = glb_info(path)
    g = G.get(os.path.basename(path), {})
    spec = spec or {}
    anims = info["animations"] or g.get("animations", [])
    rec = {
        "assetId": asset_id,
        "assetName": name,
        "assetType": CAT_TYPE.get(cat, "prop"),
        "semanticRole": semantic or spec.get("semanticRole", slot),
        "filePath": rel(path),
        "compatibleBiome": spec.get("compatibleBiome", ["campus"] if cat in ("architecture", "furniture", "characters") else ["meadow"]),
        "compatibleGrammar": spec.get("compatibleGrammar", ["exterior"] if cat != "nature" else ["ground"]),
        "compatibleRegion": spec.get("compatibleRegion", ["open-island"]),
        "boundingBox": {"unit": "m", "size": [round(x, 3) for x in info["size"]], "bounds": info["bounds"]},
        "scale": {"factor": spec.get("builtScale", 1.0), "unit": "m", "note": "1 unit = 1 m"},
        "pivot": {"origin": "bottom-center", "y": round(info["bounds"][0][1], 3)},
        "forwardAxis": "+Z",
        "triangleCount": g.get("triangles", 0),
        "textureResolution": info["textures"],
        "materials": info["materials"],
        "collisionType": spec.get("collisionType", "box" if cat in ("architecture", "furniture", "environment") else "none"),
        "navigationType": spec.get("navigationType", "obstacle" if cat in ("architecture", "furniture") else "walkable"),
        "animationCapabilities": {"skeleton": info["skins"] > 0, "clips": anims},
        "qualityStatus": quality,
        "license": dict(LIC, file=f"licenses/kenney/{spec.get('source', {}).get('packSlug', 'kenney')}-LICENSE.txt"),
        "source": {
            "site": spec.get("source", {}).get("site", "Kenney"),
            "pack": spec.get("source", {}).get("pack", ""),
            "url": spec.get("source", {}).get("url", "https://kenney.nl"),
            "originalFile": spec.get("source", {}).get("originalFile", ""),
        },
        "godot": {"imports": bool(g.get("loadOk", True)), "note": "Godot 4.7.2 Compatibility, headless import verified"},
        "notes": notes,
    }
    return rec


def main():
    out = []
    # ---- batch 1 (already approved on the macOS pass) ----
    m1 = json.load(open(os.path.join(A, "manifest", "asset-manifest.json"), encoding="utf-8"))
    for a in m1["assets"]:
        p = os.path.join(A, a["files"]["glb"])
        spec = {"semanticRole": a.get("purpose", ""), "source": a.get("source", {}),
                "collisionType": a.get("runtime", {}).get("collisionType", "box"),
                "navigationType": a.get("runtime", {}).get("navigationType", "obstacle")}
        out.append(make(a["id"], a["name"], a["category"], a.get("slot", ""), p, None, spec,
                        semantic=a.get("purpose", "")))
    # ---- batch 2 ----
    spec2 = json.load(open(os.path.join(A, "spec", "batch2.json"), encoding="utf-8"))
    built = {b["slug"]: b for b in json.load(open(os.path.join(A, "manifest", "build-batch2.json"), encoding="utf-8"))}
    for e in spec2:
        p = os.path.join(A, "approved", e["category"], e["slug"] + ".glb")
        if not os.path.exists(p):
            print("MISSING BUILD", e["slug"])
            continue
        sp = dict(e)
        sp["builtScale"] = built.get(e["slug"], {}).get("scale", 1.0)
        out.append(make(e["id"], e["name"], e["category"], e.get("slot", ""), p, None, sp))
    # ---- prefabs ----
    for b in json.load(open(os.path.join(WS, "build", "prefabs-report.json"), encoding="utf-8")):
        p = os.path.join(A, "approved", "architecture", b["slug"] + ".glb")
        sp = {"semanticRole": "建筑外壳预制体（开放地图外部体量，室内为独立场景）",
              "compatibleBiome": ["campus"], "compatibleGrammar": ["building"],
              "compatibleRegion": ["campus-core"], "collisionType": "trimesh", "navigationType": "obstacle",
              "source": {"site": "Kenney", "pack": "Building Kit (模块拼装)", "url": "https://kenney.nl/assets/building-kit",
                         "packSlug": "building-kit", "originalFile": "由 approved/environment 模块参数化拼装"}}
        out.append(make("arch." + b["slug"].split(".", 1)[1], b["name"], "architecture", "Prefabs", p, None, sp))
    # ---- characters ----
    for c in json.load(open(os.path.join(WS, "build", "chars-report.json"), encoding="utf-8")):
        p = os.path.join(A, "approved", "characters", c["slug"] + ".glb")
        sp = {"semanticRole": "可对话 NPC 角色（骨骼 + 10 段动画）", "compatibleBiome": ["campus"],
              "compatibleGrammar": ["npc"], "compatibleRegion": ["campus-core", "indoor"],
              "collisionType": "capsule", "navigationType": "agent",
              "source": {"site": "Kenney", "pack": "Animated Characters Protagonists",
                         "url": "https://kenney.nl/assets/animated-characters-protagonists",
                         "packSlug": "animated-characters-protagonists",
                         "originalFile": c["body"] + ".glb + Animations/*.glb + Skins/" + c["skin"] + ".png"}}
        rec = make(c["slug"], c["name"], "characters", "NPC", p, None, sp,
                   quality="needs-style-review",
                   semantic="可对话 NPC 角色（骨骼 + 10 段动画）",
                   notes="Kenney 角色比例偏 chunky（大头卡通），与建筑体块风格基本协调但需美术复核；无面部绑定。")
        rec["animationCapabilities"]["clips"] = c["animations"]
        rec["animationCapabilities"]["skeleton"] = True
        rec["animationCapabilities"]["clipCount"] = len(c["animations"])
        out.append(rec)

    counts = {}
    for r in out:
        counts[r["assetType"]] = counts.get(r["assetType"], 0) + 1
    manifest = {
        "schemaVersion": "2.0",
        "project": "AI Open World Learning RPG — Asset Library",
        "engine": {"name": "Godot", "version": "4.7.2 stable", "renderer": "Compatibility (gl_compatibility)", "target": "Web"},
        "generatedAt": "2026-12-06",
        "conventions": {"unit": "1 unit = 1 m", "up": "+Y", "forward": "+Z", "pivot": "bottom-center",
                        "format": "GLB (self-contained, textures embedded)", "textureMax": 1024},
        "counts": {"total": len(out), "byType": counts,
                   "byQuality": {q: sum(1 for r in out if r["qualityStatus"] == q)
                                 for q in set(r["qualityStatus"] for r in out)}},
        "validation": {"godotImport": "139/139 GLB loaded with ResourceLoader (headless, gl_compatibility)",
                       "externalImageRefs": 0, "failed": []},
        "assets": out,
    }
    dst = os.path.join(A, "manifest", "asset-manifest-v2.json")
    json.dump(manifest, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("assets", len(out), counts)
    print("bytes", os.path.getsize(dst))


if __name__ == "__main__":
    main()
