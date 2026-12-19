# 资产库 · Asset Library（v2）

**秩域 · 主元盆地** — 基于 Godot 4 的 AI 开放世界学习 RPG 的 3D 资产库。  
本目录是**第一阶段交付物**：只包含资产与资产数据，不含地图、不含游戏逻辑。

- 引擎/渲染器：Godot 4.7.2 · `gl_compatibility` · Web 目标
- 资产总量：**138 件 GLB · 63,701 三角面 · 6.17 MB**
- 许可：**全部 CC0-1.0**（可商用、无需署名，仍保留署名与原文）

---

## 目录结构

```
assets/
├─ approved/                 正式资产库（138 件 GLB，自包含）
│  ├─ environment/           建筑模块 17（墙/窗/门/地板/柱/楼梯/栏杆）
│  ├─ nature/                自然与地形 45（草地/路/水/崖/岩/树/花/桥/栅栏）
│  ├─ furniture/             家具 23
│  ├─ equipment/             设备 10
│  ├─ education/             教学设备 10
│  ├─ interactive/           交互对象 12
│  ├─ decoration/            装饰 9
│  ├─ architecture/          建筑预制体 6（House/Library/Laboratory/Research/Workshop/Tower）
│  └─ characters/            角色 6（骨骼 + 10 段动画）
├─ incoming/kenney/          20 个 Kenney 素材包原文件（再取材 + 许可凭证）
├─ licenses/                 License 原文（kenney/ 20 份）+ LICENSES.md
├─ manifest/
│  ├─ asset-manifest-v2.json 138 条 × 20 字段（主清单，World Architect 读这个）
│  ├─ build-batch2.json      批次 2 构建记录（缩放/sha256）
│  ├─ missing-assets.json    缺失资产清单（按优先级）
│  └─ asset-manifest.json    第一批 54 件旧清单（保留追溯）
├─ previews/<分类>/          每件 512² 实机渲染预览
├─ thumbnails/<分类>/        每件 256² 缩略图
├─ reports/
│  ├─ 01-现有资产盘点.md
│  ├─ 02-资产库交付报告.md
│  ├─ 03-质量检查报告.md
│  └─ sheets/                分类接触表、统一风格总览、比例板
├─ tools/                    构建与 QA 脚本（Python + Godot）
└─ materials/ textures/      材质与环境贴图（第一批）
```

## 通用约定

| 项 | 约定 |
|---|---|
| 单位 | 1 unit = 1 m |
| 上方向 | +Y |
| 正面 | +Z（门/窗/入口朝 +Z，角色面朝 +Z） |
| 原点 | 底部中心（可直接落在地面 y=0） |
| 格式 | GLB，纹理内嵌，无外部 URI |
| 纹理 | 512²（建筑/道具）、1024²（角色皮肤） |
| 模数 | 建筑 2 m 网格 / 层高 2.4 m / 墙厚 0.1 m / 门洞 0.925×2.1 m |

## Godot 用法

```gdscript
const HOUSE := preload("res://assets/approved/architecture/arch.house-01.glb")
var house := HOUSE.instantiate()
add_child(house)                       # 原点在底部中心
```

角色带 `AnimationPlayer`，clip 名为 `idle / walk / run / jump / attack / kick / punch / shoot / crouch / death`：

```gdscript
var npc := preload("res://assets/approved/characters/char.teacher-01.glb").instantiate()
add_child(npc)
npc.find_child("AnimationPlayer", true, false).play("idle")
```

资产**不含碰撞体**，需要时：

```gdscript
for mi in node.find_children("*", "MeshInstance3D", true, false):
    mi.create_trimesh_collision()
```

## 验证状态

- Godot 4.7.2 `gl_compatibility` headless 导入：**139/139 成功，0 报错**
- 全部预览图由 Godot 实机渲染（非 three.js、非离线烘焙）
- 132 件 `approved`；6 件角色 `needs-style-review`（比例偏 chunky，待美术确认）

## 已知缺口

碰撞体、LOD、角色教学动作、可开合门、室内专用模块 —— 详见 `manifest/missing-assets.json`。

## 许可

全部资产为 **CC0-1.0**（Kenney）。原文见 `licenses/kenney/`，汇总见 `licenses/LICENSES.md`。  
未使用任何许可不明、禁止商用或盗版素材。
