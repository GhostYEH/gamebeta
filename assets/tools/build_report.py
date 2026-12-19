#!/usr/bin/env python3
"""Generate the first-batch delivery report from the manifest."""
import json, os
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(os.path.join(ROOT, 'manifest/asset-manifest.json')))
MATS = json.load(open(os.path.join(ROOT, 'materials/manifest.json')))
REJ = json.load(open(os.path.join(ROOT, 'manifest/rejected.json')))
A = M['assets']
C = M['counts']; V = M['validation']

CAT = {
    'environment': ('A', '基础建筑', '地砖、平台、墙体、转角墙、门、窗、柱、楼梯、栏杆、拱门。'),
    'furniture': ('B', '家具', '工作台、书桌、椅子、凳子、柜子、书架、展示柜、推车。'),
    'equipment': ('C', '环境设备', '工业机器、实验设备、控制台、计算机终端、显示屏、储存设备。'),
    'decoration': ('D', '环境装饰', '吊灯、台灯、壁灯、植物、书、容器、装饰摆件。'),
    'interactive': ('E', '交互对象', '按钮、开关、拉杆、全息投影器、交互基座、任务标记。'),
}

def fmt_size(s):
    return ' × '.join(f'{v:.2f}'.rstrip('0').rstrip('.') for v in s)

def table(items):
    rows = ['| Asset ID | 名称 | 尺寸 X×Y×Z (m) | 三角面 | 来源 |', '|---|---|---|---:|---|']
    for a in items:
        rows.append(f"| `{a['id']}` | {a['name']} | {fmt_size(a['dimensions']['size'])} | {a['geometry']['triangles']} | {a['source']['site']} / {a['source']['pack']} |")
    return '\n'.join(rows)

src = Counter((a['source']['site'], a['source']['pack']) for a in A)
src_rows = ['| 来源 | 包 / 模型 | 件数 | 许可 | 证据 |', '|---|---|---:|---|---|']
for (site, pack), n in sorted(src.items(), key=lambda x: (x[0][0], -x[1])):
    if site == 'Kenney':
        slug = pack.lower().replace(' ', '-')
        ev = f'`licenses/kenney/{slug}-LICENSE.txt`'
    else:
        slug = 'workbench-kenney' if 'Furniture' in pack else 'pedestal-quaternius'
        ev = f'`licenses/polypizza/{slug}/LICENSE.txt`'
    src_rows.append(f'| {site} | {pack} | {n} | CC0-1.0 | {ev} |')
src_table = '\n'.join(src_rows)

rej_rows = ['| 候选 | 来源 | 许可 | 淘汰原因 |', '|---|---|---|---|']
for r in REJ['items']:
    rej_rows.append(f"| {r['name']} | {r['source']} | {r['license']} | {r.get('reasonZh') or r['reason']} |")
rej_table = '\n'.join(rej_rows)

sections = []
for cat, (g, cn, desc) in CAT.items():
    items = [a for a in A if a['category'] == cat]
    sections.append(f"### {g}. {cn}（{len(items)} 件）\n\n{desc}\n\n{table(items)}\n\n![{cn}总览](sheets/{cat}.jpg)\n")
sections = '\n'.join(sections)

md = f"""# 第一批 2.5D 资产库交付报告

日期：2026-12-06  
范围：Polished Stylized Isometric 2.5D / Balanced Quality  
状态：**第一批 54 件模型已完成**（下载 / 筛选 / 统一风格 / GLB 重导出 / 预览 / 许可 / 清单）

## 一、交付摘要

| 指标 | 结果 |
|---|---|
| 模型总数 | **54 件**（A 17 / B 11 / C 10 / D 9 / E 7） |
| 三角面总数 | **{C['trianglesTotal']:,}**，平均 {C['trianglesTotal']//54}，最大 {V['maxAssetTriangles']:,}（Pedestal） |
| GLB 总体积 | **{C['bytesTotal']:,} B（{C['bytesTotal']/1024:.0f} KB）**，最大单件 {V['maxAssetBytes']:,} B |
| 纹理 | 37 件内嵌 512×512 调色板纹理；17 件仅用 PBR 因子 |
| 外部纹理 URI | **0**（全部自包含 GLB） |
| GLB 校验 | **54 / 54** 通过 glTF 2.0 容器检查，Three.js GLTFLoader 实际加载成功 |
| 材质库 | ambientCG 6 套 1K JPG（Color / Roughness / NormalGL） |
| 预览 | 54 张 1024×1024 PNG + 54 张 512 JPEG 缩略图 + 5 张分类总览 |
| 许可 | **100% CC0 1.0**；9 条淘汰记录，0 件 CC-BY 进入 approved |

所有 54 件都有实际 `approved/**/*.glb` 文件、SHA-256、预览图、许可证据和逐件 `.json` 元数据；没有“只有名字、没有文件”的条目。

## 二、来源与许可

{src_table}

- Kenney 原始包来自项目根 `资源包/`，本次复制归档到 `incoming/kenney/_packages/`；解压后只保留 GLB/glTF、贴图、许可与预览，FBX/OBJ/DAE/STL 已清理。
- Quaternius 官网每个包的 Download 按钮跳转 Google Drive 文件夹，Playwright 打开 60 秒超时，无法稳定下载；因此改用 Poly Pizza 的 Quaternius 作者目录按件获取，Pedestal 为 Quaternius 官方模型、CC0。
- Poly Pizza 站点不稳定（curl 常 000 / SSL read timeout），下载采用 `curl --max-time` 多次重试；每件保留 `source-page.html` 与 `meta.json` 作为许可证据。
- ambientCG 通过 `https://ambientcg.com/get?file=<id>_1K-JPG.zip` 下载；许可页明确全部资产为 CC0 1.0。

许可原文与逐件清单见 `licenses/LICENSES.md`、`licenses/licenses.json`。

## 三、筛选方法与淘汰记录

筛选不是按名称勾选，而是逐件执行：

1. **实际加载**：用 trimesh 5.2.2 解析 GLB，记录边界、三角面、材质、纹理、外部 URI；再用 Three.js GLTFLoader 在浏览器中真实加载。
2. **实际预览**：每件渲染 1024×1024 等距图，在固定 35.264° 相机下检查轮廓、朝向、比例和可读性。
3. **风格检查**：是否过度写实、是否与暖象牙 / 青绿 / 橙金冲突、是否像纸片或来源风格混杂。
4. **几何与材质**：是否零厚度、是否共面闪烁、是否缺 UV、纹理是否清晰、是否多材质过碎。
5. **比例与坐标**：是否米制、原点是否可统一、墙/门/窗/楼梯朝向是否一致。
6. **许可**：优先 CC0；CC-BY 必须逐件核实并保留署名，本批最终未采用任何 CC-BY。

{rej_table}

淘汰件保留在 `incoming/`，不进入 `approved/`；未实际转换成功的模型没有计入 54 件。

## 四、统一风格改造

![调色板](palette.png)

### 4.1 色彩体系

以暖象牙白为建筑与中性主体，青绿为屏幕/玻璃/软装，橙金为木质与金属重点：

- 象牙：`#EADCC4` / `#F7EFE0` / `#D6C4A8` / `#FFF6E4`
- 青绿：`#18544F` / `#288278` / `#60A89D` / `#98C8BE`
- 橙金：`#8C501C` / `#C67F2D` / `#DEA552`
- 辅助：陶土红 `#B4654B`、石板灰 `#6F7B7B`、橄榄绿 `#8A8A4E`、灰紫 `#9C7B8A`

映射规则写在 `tools/style_transform.py`：低饱和颜色走暖中性 ramp；木材质强制金；金属走象牙/骨白；布料走青绿；玻璃走浅青绿半透明；其余按 HSV 色相分档。没有对所有场景强制同一配色，`style-profile.json` 另给了 lab / industrial / archive 的 Biome 覆盖建议。

### 4.2 材质

- 默认：metallic 0，roughness 0.78
- 金属：metallic 0.35，roughness 0.48
- 木/布：metallic 0，roughness 0.72
- 玻璃：metallic 0，roughness 0.12，alphaMode BLEND，alpha 0.66
- 地板、平台、任务箭头按需 doubleSided；其余关闭，减少透明排序与背面绘制

### 4.3 几何标准化

- 1 unit = 1 meter；Y-up；+Z 为正面。
- 原点统一为 **底部中心**：XZ 居中、minY = 0，可直接放在地面/楼层高度。
- 墙体统一为沿 X 长、正面 +Z；门、窗、拱与墙同平面。
- 楼梯统一朝 +Z 上行。
- 家具逐件标定比例，例如 workbench ×4.2、desk ×2.05、chair ×1.67、cabinet ×2.0、plant ×1.8、pedestal ×0.4；全部记录在 manifest 的 `runtime.scale`。
- 控制台与计算机终端额外旋转 90°，确保在默认等距相机下屏幕和键盘朝向观众；墙/门/窗统一 -90° 使正面朝 +Z。

### 4.4 预览光照

正交等距相机（方位 45°、仰角 35.264°），ACESFilmic tone mapping，曝光 0.94；暖主光 2.9、青色补光 0.55、金色轮廓光 0.5；PCFSoft 阴影。预览参数固化在 `tools/render.html`，后续新资产可用同一套渲染任务批量出图。

## 五、GLB 转换与检查结果

本批入选素材的输入格式全部是 **GLB / glTF**：Kenney 的 `Models/GLB format`（Furniture Kit 的 `Models/GLTF format` 实际也是 GLB 容器）与 Poly Pizza 的静态 GLB。**没有需要 Blender 转换的 FBX/OBJ**，因此本批未引入 Blender；处理链为 trimesh 读取 → 变换 → 材质重映射 → 重新导出 GLB。

| 检查项 | 结果 |
|---|---|
| glTF magic / version | 54 / 54 为 `glTF`，version 2 |
| 声明长度 vs 实际长度 | 54 / 54 一致 |
| 外部图片 URI | **0** |
| 内嵌纹理 | 37 件，全部 512×512 PNG |
| 无纹理（纯 PBR 因子） | 17 件 |
| 三角面 | 合计 {C['trianglesTotal']:,}；最小 10；最大 {V['maxAssetTriangles']:,} |
| 单件体积 | 最大 {V['maxAssetBytes']:,} B；合计 {C['bytesTotal']:,} B |
| 材质/primitive | 95 个 primitive；单件最多 6 个 |
| Three.js 实际加载 | 54 / 54 成功 |

Kenney 原 GLB 引用外部 `Textures/colormap.png`；重导出时已把该 512×512 调色板内嵌进 GLB 的 bufferView，所以部署时不需要再带 `Textures/` 目录，也不会出现 404。Poly 的 3 件 CC-BY 模型在 GLTFLoader 中报 `Invalid typed array length`，说明缓冲损坏，已淘汰而非“转换失败后硬标完成”。

## 六、资产分类清单

{sections}

## 七、性能与 LOD

- 全部 54 件合计 **{C['trianglesTotal']:,} 三角面 / {C['bytesTotal']/1024:.0f} KB**；一个场景全部加载也远低于浏览器与集成显卡的压力线。
- 单件最大 1,182 三角面 / 65 KB（Pedestal），适合作为交互焦点；常规地砖 12 面、墙 10 面、门 172 面。
- 纹理上限 512×512，低于 Balanced Quality 的 1K 预算；没有为了“看起来更细”而把调色板纹理上采样到 1K/2K，避免虚假细节与体积膨胀。
- 重复构件（地砖、墙、栏杆、平台）建议 Runtime 用 `InstancedMesh`；37 件带纹理资产使用同一套 Kenney 调色板体系；同一包内的贴图可能完全相同，运行时可按 SHA-256 或纹理 URL 去重缓存。
- **LOD**：本批只生成 LOD0。所有资产已低于 1.3k 三角面，LOD0 已足够轻；manifest 中保留了 `lod.generated` 与 `lod.planned` 字段，后续按 `<slug>.lod1.glb` / `<slug>.lod2.glb` 扩展即可，不需要改数据结构。

## 八、文件组织与复现

```text
assets/
├─ approved/
│  ├─ environment/     17 GLB + 17 .json
│  ├─ furniture/       11 GLB + 11 .json
│  ├─ equipment/       10 GLB + 10 .json
│  ├─ decoration/       9 GLB +  9 .json
│  ├─ interactive/      7 GLB +  7 .json
│  └─ education/        README（本批无教学道具，预留）
├─ incoming/
│  ├─ kenney/           9 个解压包 + _packages/ 9 个原始 ZIP
│  ├─ polypizza/        2 件采用 + 4 件淘汰，含页面与 meta 证据
│  └─ ambientcg/        6 套 1K 材质解压 + 原始 ZIP
├─ materials/           6 套材质（Color / Roughness / NormalGL + swatch）
├─ previews/            54 张 1024 PNG
├─ thumbnails/          54 张 512 JPG
├─ licenses/            Kenney / Poly Pizza / ambientCG 原文与汇总
├─ manifest/            asset-manifest.json、style-profile.json、download-list.json、rejected.json、glb-report.json、render-jobs.json
├─ reports/             本报告、下载清单、分类总览、调色板
├─ spec/                assets.json（54 条规格）
├─ tools/               style_transform.py、build_library.py、glb_report.py、build_manifest.py、render.html、render-batch.mjs、postprocess.py
└─ README.md
```

复现命令（在项目根 `/Volumes/Untitled/组件测试` 执行）：

```bash
python3 assets/tools/build_library.py
python3 assets/tools/glb_report.py assets/approved/*/*.glb > assets/manifest/glb-report.json
python3 assets/tools/build_manifest.py
python3 assets/tools/build_licenses.py
python3 assets/tools/build_download_list.py
python3 assets/tools/make_render_jobs.py
node assets/tools/serve.mjs &          # 127.0.0.1:8912
node assets/tools/render-batch.mjs assets/manifest/render-jobs.json
python3 assets/tools/postprocess.py
```

## 九、已知边界

1. **没有 Blender 环节**：本批输入全是 GLB/glTF，直接重导出即可；若下一批引入 FBX/OBJ，需要补 Blender 转换并重新验证材质、贴图、比例。
2. **LOD 未实际生成**：当前 LOD0 已足够轻；LOD1/2 仅保留命名与 manifest 字段，不虚报为已生成。
3. **ambientCG 材质未烘焙进低模**：6 套 1K 材质作为场景大表面材质库使用（地板、墙、软包），不混进低多边形道具，以免破坏统一卡通风格。
4. **17 件无纹理**：仅靠 PBR 因子与调色板，细节低于带纹理资产；这是低模风格的一部分，不是加载失败。
5. **部分地砖偏素**：`env.floor-tile-*` 是 2×2 / 1×2 / 1×1 的纯色模块，方便平铺与运行时换材质；如果场景需要更细的地面，优先用 ambientCG `PavingStones070` / `Tiles074` 做材质层，而不是加高模。
6. **个别装饰的观看角度**：`deco.wall-lamp-01` 是壁挂件，单独看像悬浮碗；`deco.prop-02` 是平放齿轮，适合地面/台面装饰。两者在场景中按安装面摆放即可。
7. **控制台/终端屏幕是金色而非青绿**：Kenney 单一调色板纹理无法按部件改色；保留金色作为“操作面”强调，显示屏资产本身已是青绿。若必须统一为青绿，需要拆分几何或做局部贴图，属于下一批可选优化。
8. **education 为空**：A–E 五组任务没有教学道具；目录保留并写了 README，避免误判为漏交。
9. **Quaternius 官网下载受限**：官方包跳转 Google Drive，本次只通过 Poly Pizza 取到 1 件 Quaternius 模型；下一批可重试官网直链或联系作者镜像。
10. **未修改任何 Runtime / SceneDesign / GameSpec Compiler 代码**：本报告与资产库只新增 `assets/`，不改 `world-design-app` 及其他 Agent 的文件。

## 十、下一批建议

- 补 education 类：知识碑、公式投影牌、答题台、章节标识。
- 为 5–8 件核心资产生成 LOD1/LOD2，验证 Three.js `LOD` 切换。
- 用 ambientCG 材质做 2–3 个 Biome 的地面/墙面样例，确认与低模道具的融合度。
- 重试 Quaternius 官方包（Buildings / Furniture / Sci-Fi），优先补中高模设备与实验器材。
- 若需要更强的“中高细节”，可在保持同一调色板与材质规则的前提下引入 Quaternius 高模，单件面数控制在 5k–15k，并单独做 LOD。

---

Asset Agent · 2026-12-06
"""
open(os.path.join(ROOT, 'reports/第一批资产库交付报告.md'), 'w').write(md)
print('report chars', len(md))
