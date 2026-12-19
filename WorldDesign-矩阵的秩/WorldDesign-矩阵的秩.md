# 秩域 · 主元盆地
## World Design Document / 世界设计文档

- 世界 ID：`world.rank-basin`
- 世界版本：`1.0.0`
- Schema：`world-spec/1.0`
- 课程：矩阵的秩（本科线性代数，90 分钟）
- 结构：Hybrid Open World = 开放主地图 + 可进入建筑 + 独立室内场景
- 画风：Polished Stylized Isometric 2.5D
- 目标运行时：Godot 4 / GDScript / Compatibility / Web（当前仓库尚未提供 Godot 工程，见第 1 节 P0）

---

## 0. 先说结论：为什么现在看起来不像“2.5D 探索世界”

不是你“不会做 2.5D”，而是上一版从源头把世界写成了**单屏教学展台**。

现有 `KnowledgeGame.ts` 的实际世界合同是：

- `addRectDeck(18.1, 13.7)`：一块 18.1 × 13.7 m、厚 0.9 m 的矩形台面；
- `addBackWall`：台面后立一面 4.6 m 高的墙；
- 玩家移动硬编码 `halfWidth: 8.55 / halfDepth: 6.35`；
- NPC 是胶囊身体 + 球形头 + 圆锥帽 + Canvas 名牌；
- 关卡数据 `classroom-matrix.json` 把 `scene.camera` 写成“斜俯视，岛屿全貌可见”，`layout.bounds` 写死 `x[-7.6,7.6] / z[-6.4,6.4]`；
- 所谓 2.5D 改造只改了相机（54° 俯角、FOV 32°），没有地形、区域、路径网络、高度差、门、室内切换、地图与小地图。

所以它“看起来像课堂小游戏”是必然的：**相机是 2.5D 的，世界合同仍然是单屏舞台。** 真正的 2.5D 探索世界至少要满足六条：

1. 连续可行走地形，而不是一块矩形台；
2. 区域之间有主路、支路、门禁和可达性差异；
3. 固定等距相机跟随玩家，但不旋转、不自由缩放；
4. 建筑可进入，室内是独立场景，进出有传送门与出生点；
5. 任务状态、学习状态、证据跨场景保留；
6. 有世界地图/小地图/方向指引，玩家知道“下一步去哪”。

本文件按这六条重写世界合同。原来的单屏舞台不再作为主场景，只保留其交互与教学逻辑作为“室内活动原型”。

---

## 1. 输入审计：哪些资料可用，哪些必须先说清楚

| 输入 | 实际状态 | 本设计如何处理 |
|---|---|---|
| Learning Design | `learning-design-from-plan-latest.json`，`designId = ld-01bb8cb18e15`，矩阵主题，90 分钟，本科，7 个知识点，3 个目标 | **作为教学权威**：所有 KP、目标、评估以它为准 |
| 另一份 Learning Design | `learning-design-latest.json` 是“分数的基本性质”（K12 小学） | 不使用；避免把小学内容混进矩阵课程 |
| Game Design | `game-design-latest.json`，`gameDesignId = gd-81ff420b69e7`，矩阵主题，2 missions / 3 levels / 5 tasks | 只作为**交互骨架**；其 `learningDesignRef` 指向 `ld-a9a6332975cb`，与可用 LD 不一致，不能假装一致 |
| Asset Manifest | `assets/manifest/asset-manifest.json`，54 个 GLB，类别 environment / furniture / equipment / interactive / decoration，全部 ≤1.3k 三角面 | 54/54 全部被引用；不足部分列入 Missing Asset Request |
| Style Profile | `assets/manifest/style-profile.json`，象牙/青绿/金色，正交等距 45° 方位、35.264° 仰角 | 作为相机、材质、灯光、UI 的统一基准 |
| Godot 工程 | **没有找到**：`G:\组件测试` 及 `G:\` 深度 3 内没有 `project.godot`、`.tscn`、`.gd` | **P0 缺失**；本设计按 Godot 4 合同输出，但实现前必须确认运行时 |
| 现有主应用 | `world-design-app` 是 Vite + Three.js + Rust/WASM，不是 Godot | 若继续 Three.js，WorldSpec 仍可用，但 Runtime 需要另一套解释；不能把 Godot 规范直接当成已完成 |

### 版本对账结论

- **教学权威 = Learning Design（矩阵，`ld-01bb8cb18e15`）**。
- Game Design 的任务链只借用“任务—活动—证据”的结构，不沿用其 KP 命名。
- Game Design 的“初等矩阵 / Gauss-Jordan”不在 LD 的 7 个 KP 中，已放入 `act.02b.elementary-matrix-match` 作为**可选 enrichment**，不参与 required 评估。
- 三场景规划书第三站“核像工坊 / rank-nullity”不在当前 LD 的 7 个 KP 中，已改为“可逆性观测台 / `kp.rank-invertibility`”，避免超纲。

---

## 2. 世界概念

### 2.1 一句话

**线性代数不是一堆符号，而是一条“信息之河”。矩阵是河上的闸门，秩是同时能放行的独立信息通道数量。零化潮正在让主元熄灭，解集信号开始互相矛盾；玩家作为秩巡检员，要沿盆地重新点亮主元链。**

### 2.2 世界元信息

- **World Theme**：信息之河 / 矩阵闸门 / 主元盆地。
- **World Premise**：秩域的九座矩阵闸门靠主元维持；零化潮让主元逐座消失，河网开始把相关列误当成独立通道。
- **World Identity**：一座建在旧线性代数观测站上的盆地城，象牙石、青绿玻璃、黄铜刻度是它的三种基本材料。
- **Main Story**：巡检员从南岸渡口进入，沿主元大道修复三座设施的主元灯，收集四份证据，最终在秩核心重新点亮 3×3 矩阵框。
- **Player Role**：秩巡检员（Rank Inspector），不是学生、不是法师；他的工作是“读数、验算、留证”。
- **Main Conflict**：零化潮 vs 主元链；表面是设备故障，底层是“把相关列当成独立列”“只看 rank(A) 不看 rank([A|b])”“把方阵满秩当成理所当然”三类错误。
- **Learning Motivation**：每修复一座设施，主元大道就向前延伸一段；学习目标不是支线，而是推进剧情的唯一通行证。

### 2.3 叙事推进与教学推进的绑定

| 剧情节点 | 教学节点 | 玩家获得 |
|---|---|---|
| 渡口报到 | 移动、对话、看地图 | 巡检徽章 |
| 主元展厅主元灯熄灭 | 秩的定义、合法行变换、行阶梯形、主元计数 | 秩记录单 |
| 信息花园的档案树枯萎 | 主元列回取原矩阵、极大无关组、列相关性 | 主元列凭证 |
| 诊断院信号矛盾 | rank(A) vs rank([A|b])、解型、自由度 | 解型表 |
| 观测台棱镜失稳 | rank(A)=n 与可逆、奇异时的非零核向量 | 可逆性报告 |
| 秩核心闸门关闭 | 无提示终审，混合考察 | 终审回执 / 通关 |

---

## 3. 空间结构总览

### 3.1 世界尺度

- 世界 bounds：`x[-56, 56]`、`z[-68, 44]`、`y[-1.2, 12]`。
- 平面尺寸：112 × 112 m；可玩面积约 9,800 m²。
- 步行速度 4.5 m/s，跑速 6.2 m/s；南岸渡口到秩核心约 25 s。
- 结构：**7 个室外区域 + 5 座建筑 + 3 个可进入室内 + 1 个最终高台**。
- 不是“一个固定矩形舞台”；也不是“为了开放而无限放大”。112 m 是 90 分钟课程能走完、能记住、能教学的尺度。

### 3.2 主结构

```text
                     [秩核心 / 终审高台]
                              │
                        零化池桥 + 台阶
                              │
[增广诊断院] ── 诊断院支路 ── [主元大道北段] ── 东支路 ── [可逆性观测台]
                              │
                         [主元广场]
                        ╱          ╲
              西支路                花园小径
                │                      │
        [主元展厅]                [信息花园 / 档案亭]
                ╲                      ╱
                 展厅—花园捷径（回环）
                              │
                         [南岸渡口 / 出生]
```

### 3.3 相机合同

- 投影：正交（Orthographic）。
- 方位：45°；仰角：35.264°；ortho size 24。
- 跟随玩家，**不旋转**；offset `[16, 16.8, 16]`，lookAt offset `[0, 0.8, 0]`。
- near 0.1，far 220。
- 相机可见性约束：主路 7 m、支路 5 m 在 ortho size 24 下始终可读；建筑高度 4.5–11 m，不遮挡主路视线；高台与零化池桥在核心区域形成明确的天际线。

### 3.4 地图产物索引

- `maps/01-世界总览.png`：世界总览（俯视布局）。
- `maps/02-区域关系.png`：区域关系与解锁图。
- `maps/03-道路与连接.png`：主要道路、支路、桥、台阶与步行时间。
- `maps/04-建筑布局.png`：三座室内平面 + 全部建筑体块表。
- `maps/05-NPC与任务.png`：6 个 NPC 与 7 个任务的落点。
- `maps/06-教学目标映射.png`：目标 → KP → 空间 → NPC/活动 → 评估。
- `maps/07-等距概念图.png`：等距视角气氛概念图（辅助，不是最终关卡）。

---

## 4. 七个室外区域

> 每个区域都按 Agent 2 规范写清：名称、主题、教学目的、游戏目的、建筑、NPC、任务、进入条件、离开条件、连接。完整字段见 `WorldSpec-矩阵的秩.json → regions[]`。

### 4.1 `region.arrival-dock` 南岸渡口

- **类型**：story / 出生。
- **bounds**：`x[-14, 14]`、`z[26, 42]`。
- **主题**：浅色石阶、青铜灯柱、巡检地图碑；南岸是进入秩域的唯一入口。
- **教学目的**：不承载新知识；完成移动、对话、查看地图三项操作，建立“先看目标、再动手”的巡检习惯。
- **游戏目的**：出生点、任务板、世界观导入、第一段引导对话。
- **建筑**：`building.dock-kiosk`（巡检亭，8×6 m，高 4.5 m，开放亭，无室内）。
- **NPC**：`npc.alan` 阿岚（渡口引导员 / quest-giver），站位 `[-6, 0, 39]`。
- **任务**：`quest.00.dock-briefing` 渡口报到。
- **进入条件**：新游戏开始。
- **离开条件**：与阿岚完成对话，领取巡检徽章。
- **连接**：`path.spawn-main` → `region.central-plaza`。

### 4.2 `region.central-plaza` 主元广场

- **类型**：hub / 交通枢纽。
- **bounds**：`x[-22, 22]`、`z[-8, 22]`。
- **主题**：盆地中心的开阔石铺广场，中央矗立主元方尖碑；三条支路分别通往三座设施。
- **教学目的**：用空间强化“主元是定位点”的直觉：方尖碑的九圈灯环对应九宫格位置，玩家在这里学会用行列定位。
- **游戏目的**：开放地图的交通枢纽、方向辨认、伴飞无人机首次加入、三条任务支路的入口。
- **建筑**：无；地标 `landmark.pivot-obelisk` 主元方尖碑（`[-9, 0.3, 8]`）。
- **NPC**：`npc.zero` 零点（伴飞无人机 / companion），站位 `[0, 0.3, 14]`。
- **任务**：无；承担全部支路的“总入口”。
- **进入条件**：离开渡口后自动进入。
- **离开条件**：无；可自由往返。
- **连接**：`path.spawn-main`（南）、`path.west-branch`（西）、`path.east-branch`（东）、`path.clinic-branch`（西北）、`path.garden`（西南）、`path.main-north`（北）。

### 4.3 `region.pivot-gallery` 主元展厅区

- **类型**：teaching / 第一座主设施。
- **bounds**：`x[-50, -18]`、`z[-8, 20]`。
- **主题**：象牙石与青绿玻璃的长厅，外墙嵌着巨大的行阶梯形浮雕；东门朝向主元广场。
- **教学目的**：承载 `goal.1`：秩的定义、三类合法行变换、行阶梯形与主元计数；玩家在这里完成“秩记录单”。
- **游戏目的**：第一座主设施；行变换卡桌、3×4 矩阵整备台、主元墙；解锁信息花园。
- **建筑**：`building.pivot-gallery`（24×18 m，高 8.5 m，东入口 `[-22, 0.3, 6]`，可进入）。
- **室内**：`interior.pivot-gallery`（24×18 m）。
- **NPC**：`npc.cheng` 澄（主元展厅馆长 / teacher），室内站位 `[-2, 0, -4]`。
- **任务**：`quest.01.pivot-record` 秩记录单。
- **进入条件**：与阿岚对话后，西门解锁。
- **离开条件**：提交秩记录单，澄确认主元灯恢复。
- **连接**：`path.west-branch` → 主元广场；`path.gallery-garden` → 信息花园；`portal.pivot-entry/exit` ↔ 室内。

### 4.4 `region.equation-court` 增广诊断区

- **类型**：laboratory / 第二座主设施。
- **bounds**：`x[-44, -4]`、`z[-40, -8]`。
- **主题**：一座带双塔与青绿玻璃诊断窗的院落；南门上方悬着 `[A|b]` 的青铜双拱。
- **教学目的**：承载 `goal.3` 的解型部分：比较 `rank(A)` 与 `rank([A|b])`，判定无解 / 唯一解 / 无穷多解，写出自由度。
- **游戏目的**：第二座主设施；参数 a 的增广矩阵诊断台、解型墙、参数拨杆；解锁观测台。
- **建筑**：`building.equation-clinic`（24×18 m，高 9.5 m，南入口 `[-24, 0.6, -17]`，可进入）。
- **室内**：`interior.equation-clinic`（24×18 m）。
- **NPC**：`npc.heng` 衡（增广诊断院主治 / specialist），室内站位 `[0, 0, 4]`。
- **任务**：`quest.03.solution-diagnosis` 解型表。
- **进入条件**：完成主元列凭证后，诊断院南门解锁。
- **离开条件**：提交解型表，衡确认信号一致。
- **连接**：`path.clinic-branch` → 主元广场；`portal.clinic-entry/exit` ↔ 室内。

### 4.5 `region.observatory-terrace` 可逆性观测区

- **类型**：challenge / 第三座主设施。
- **bounds**：`x[18, 50]`、`z[-8, 20]`。
- **主题**：一座高塔，塔顶悬浮青绿棱镜；西门的黄铜刻度环对应 n 阶方阵的 n 个主元。
- **教学目的**：承载 `goal.3` 的可逆性部分：`rank(A)=n` 当且仅当 A 可逆；奇异时齐次方程有非零解，信息不可完全还原。
- **游戏目的**：第三座主设施；参数 t 的秩棱镜、核空间井、可逆性台；解锁秩核心。
- **建筑**：`building.invertibility-observatory`（22×22 m，高 11 m，西入口 `[23, 0.3, 6]`，可进入）。
- **室内**：`interior.invertibility-observatory`（22×20 m）。
- **NPC**：`npc.xian` 弦（可逆性观测台总工程师 / teacher），室内站位 `[5, 0, 0]`。
- **任务**：`quest.04.invertibility` 可逆性报告。
- **进入条件**：完成解型表后，观测台西门解锁。
- **离开条件**：提交可逆性报告，弦确认棱镜稳定。
- **连接**：`path.east-branch` → 主元广场；`portal.observatory-entry/exit` ↔ 室内。

### 4.6 `region.info-garden` 信息花园

- **类型**：exploration / 第二段教学空间。
- **bounds**：`x[-52, -20]`、`z[22, 42]`。
- **主题**：盆地西南的开放花园，浅水塘、低篱、全息信息树；档案亭藏在树影后。
- **教学目的**：承载 `goal.2`：主元列回取原矩阵的极大无关组，用秩判断列向量组线性相关/无关。
- **游戏目的**：第二段教学空间；尺的档案亭、主元列板、三枚秩碎片；提供可选探索与提示。
- **建筑**：`building.archive-pavilion`（档案亭，8×8 m，高 5 m，开放亭，无室内）。
- **NPC**：`npc.chi` 尺（信息花园档案员 / researcher），站位 `[-40, 0, 40]`。
- **任务**：`quest.02.pivot-witness` 主元列凭证；支线 `quest.side.garden-fragments` 花园里的三枚秩碎片。
- **进入条件**：完成秩记录单后，尺在档案亭出现。
- **离开条件**：提交主元列凭证。
- **连接**：`path.garden` → 主元广场；`path.gallery-garden` → 主元展厅区；`path.archive-pavilion` → 档案亭。

### 4.7 `region.rank-core` 秩核心

- **类型**：challenge / 终审。
- **bounds**：`x[-20, 20]`、`z[-64, -38]`。
- **主题**：盆地最北端的高台，前方是零化池与一座窄桥；高台上悬浮巨大的 3×3 矩阵框，九圈灯环等待重新点亮。
- **教学目的**：承载终审：混合考察秩计算、解型判断、可逆性；无提示，必须独立完成。
- **游戏目的**：最终区域；四份证据插入四槽，开启终审控制台；完成即通关。
- **建筑**：无；地标 `landmark.rank-core-matrix` 秩核心矩阵框（`[0, 1.6, -56]`）、`landmark.evidence-slot` 证据槽（`[0, 1.6, -58]`）。
- **NPC**：`npc.zero` 零点（伴飞无人机 / companion），终审时在核心台旁。
- **任务**：`quest.05.rank-core` 秩核心终审。
- **进入条件**：集齐四份证据，零化池桥解锁。
- **离开条件**：完成终审，主元链点亮。
- **连接**：`path.main-north` → 桥 `path.pool-bridge` → 台阶 `path.core-stairs` → 高台。

---

## 5. 建筑与室内

### 5.1 五座建筑

| buildingId | 名称 | 底面（m） | 高度 | 入口 | 室内 |
|---|---|---:|---:|---|---|
| `building.dock-kiosk` | 巡检亭 | 8×6 | 4.5 | 南 `[-8,0,30]` | 无 |
| `building.pivot-gallery` | 主元展厅 | 24×18 | 8.5 | 东 `[-22,0.3,6]` | `interior.pivot-gallery` |
| `building.equation-clinic` | 增广诊断院 | 24×18 | 9.5 | 南 `[-24,0.6,-17]` | `interior.equation-clinic` |
| `building.invertibility-observatory` | 可逆性观测台 | 22×22 | 11 | 西 `[23,0.3,6]` | `interior.invertibility-observatory` |
| `building.archive-pavilion` | 档案亭 | 8×8 | 5 | 南 `[-40,0,28]` | 无 |

### 5.2 三座室内

| interiorId | 尺寸 | 主功能区 | NPC | 主活动 |
|---|---|---|---:|---|
| `interior.pivot-gallery` | 24×18 m | 入口区、行变换实验区、3×4 矩阵台、主元墙、档案角 | 澄 | `act.01` / `act.02` / `act.02b` |
| `interior.equation-clinic` | 24×18 m | 入口区、`[A\|b]` 诊断台、解型墙、参数实验室、周转柜 | 衡 | `act.04` |
| `interior.invertibility-observatory` | 22×20 m | 入口区、秩棱镜、核空间井、可逆性台、状态屏 | 弦 | `act.05` |

**室内原则**：

1. 一次只加载当前一座室内；退出即卸载。
2. 室内坐标是“本场景局部坐标”，入口/出口与室外传送门一一对应。
3. 室内不重复铺大地形；用 1 m 网格、台面、墙面、设备表达空间。
4. 家具按 0.4 m 网格对齐；NPC 站位不放在控制台内部，站在可交谈的侧前方。

---

## 6. NPC 规划

| npcId | 名称 | 角色 | 位置 | 绑定目标 | 任务 | 资产状态 |
|---|---|---|---|---|---|---|
| `npc.alan` | 阿岚 | quest-giver / 渡口引导员 | `region.arrival-dock [-6,0,39]` | 无（导入） | `quest.00` | 程序化胶囊占位；请求 `char.npc-guide-01` |
| `npc.zero` | 零点 | companion / 伴飞无人机 | `region.central-plaza [0,0.3,14]` | goal.1 / goal.2 / goal.3 | `quest.05` | 程序化球+环占位；请求 `char.drone-companion-01` |
| `npc.cheng` | 澄 | teacher / 主元展厅馆长 | `interior.pivot-gallery [-2,0,-4]` | goal.1 | `quest.01` | 程序化胶囊占位；请求 `char.npc-curator-01` |
| `npc.chi` | 尺 | researcher / 信息花园档案员 | `region.info-garden [-40,0,40]` | goal.2 | `quest.02` / `quest.side` | 程序化胶囊占位；请求 `char.npc-archivist-01` |
| `npc.heng` | 衡 | specialist / 增广诊断院主治 | `interior.equation-clinic [0,0,4]` | goal.3 | `quest.03` | 程序化胶囊占位；请求 `char.npc-doctor-01` |
| `npc.xian` | 弦 | teacher / 可逆性观测台总工程师 | `interior.invertibility-observatory [5,0,0]` | goal.3 | `quest.04` | 程序化胶囊占位；请求 `char.npc-engineer-01` |

**NPC 对话必须支持七件事**：知识讲解、例子解释、苏格拉底式提问、错误诊断、分层提示、学习检查、知识总结。不能只播放大段 AI 文本。

**分层提示**（零点）：

- L1：复述当前目标与已完成的证据。
- L2：指出“先看秩/先看两秩/先看主元列”的下一步。
- L3：给出一个具体反例或一个可操作的检查问题。
- 终审时关闭 L3，只保留 L1。

---

## 7. 任务链、活动与评估

### 7.1 主线任务链

```text
quest.00 渡口报到
  └─ quest.01 秩记录单（主元展厅）
       └─ quest.02 主元列凭证（信息花园）
            └─ quest.03 解型表（增广诊断院）
                 └─ quest.04 可逆性报告（可逆性观测台）
                      └─ quest.05 秩核心终审（秩核心）
```

支线：`quest.side.garden-fragments` 花园里的三枚秩碎片（在 `quest.01` 后解锁，不阻断主线）。

### 7.2 九个活动

| activityId | 名称 | 场景 | 交互物 | 说明 |
|---|---|---|---|---|
| `act.00.orientation` | 渡口报到 | 南岸渡口 | `int.quest-board.dock` | 移动、对话、地图三项操作 |
| `act.01.row-op-sort` | 三类合法行变换分拣 | 主元展厅室内 | `int.rowop-cards` | 交换 / 非零倍乘 / 倍加 |
| `act.02.echelon-console` | 3×4 行阶梯形整备台 | 主元展厅室内 | `int.matrix-console.gallery` | 逐步化阶梯形，数主元 |
| `act.02b.elementary-matrix-match` | 初等矩阵配对（可选） | 主元展厅室内 | `int.matrix-console.gallery` | 只做 enrichment，不参与 required 评估 |
| `act.03.pivot-witness` | 主元列回取与列相关性 | 信息花园 | `int.archive-board.garden` | 主元列号回原矩阵取列；极大无关组 |
| `act.04.solution-console` | 含参数 a 的增广矩阵诊断 | 增广诊断院室内 | `int.augmented-console.clinic` | 比较两秩，判定解型与自由度 |
| `act.05.invertibility-prism` | 含参数 t 的可逆性棱镜 | 可逆性观测台室内 | `int.rank-prism.observatory` | `rank(A)=n` 与可逆；奇异时非零核向量 |
| `act.06.final-audit` | 秩核心终审 | 秩核心 | `int.core-console` | 无提示，混合考察 |
| `act.side.fragments` | 三枚秩碎片 | 信息花园 | `int.fragment-1/2/3` | 可选探索，补提示 |

### 7.3 五份评估

| assessmentId | 目标 | 证据 | 通过标准（摘要） |
|---|---|---|---|
| `assess.rank-record` | goal.1 | `ev.rank-record` | 每步属于三类合法变换；主元逐行右移；主元数 = 所报秩；最终行阶梯形 |
| `assess.pivot-witness` | goal.2 | `ev.pivot-witness` | 主元列号正确；回原矩阵取列；极大无关组；相关/无关判断有依据 |
| `assess.solution-chart` | goal.3 | `ev.solution-chart` | 两秩比较正确；解型正确；自由度 `n-rank(A)`；有一个回代验证 |
| `assess.invertibility-report` | goal.3 | `ev.invertibility-report` | `rank(A)=n` 与可逆对应；奇异时给出非零核向量；区分方阵/非方阵 |
| `assess.final-audit` | goal.final | `ev.final-audit` | 二选一混合题正确；推理简明；用时与提示次数在阈值内 |

---

## 8. 教学 → 空间映射

| 学习目标 | 知识点 | 空间 | NPC / 活动 | 评估 / 证据 |
|---|---|---|---|---|
| `goal.1` 秩与主元 | `kp.rank-definition`、`kp.row-ops-invariance`、`kp.echelon-pivot-count` | `region.pivot-gallery` + `interior.pivot-gallery` | 澄 / 零点；`act.01`、`act.02` | `assess.rank-record` / `ev.rank-record` |
| `goal.2` 主元列与相关性 | `kp.pivot-columns-max-independent`、`kp.rank-column-independence` | `region.info-garden` | 尺；`act.03` | `assess.pivot-witness` / `ev.pivot-witness` |
| `goal.3` 解型与可逆 | `kp.rank-linear-system`、`kp.rank-invertibility` | `region.equation-court` + `interior.equation-clinic` + `region.observatory-terrace` + `interior.invertibility-observatory` | 衡 / 弦；`act.04`、`act.05` | `assess.solution-chart` + `assess.invertibility-report` |
| `goal.final` 无提示终审 | 全部 7 个 KP | `region.rank-core` | 零点；`act.06` | `assess.final-audit` / `ev.final-audit` |

**覆盖检查**：7/7 KP 全部有空间载体；4/4 目标全部有活动与评估；54/54 manifest 资产全部被引用；`ValidationReport.json` 为 0 errors / 0 warnings。

---

## 9. 资产匹配与缺失请求

### 9.1 已有资产

- 54 个 GLB，全部来自 `assets/manifest/asset-manifest.json`。
- 类别：environment / furniture / equipment / interactive / decoration。
- 三角面全部 ≤1.3k；适合 Web 与低配设备。
- 映射表：`AssetMapping.csv`（54 行，UTF-8 BOM）。

### 9.2 缺失资产

共 26 项：

- **P0：8 项**：6 个角色模型（阿岚、零点、澄、尺、衡、弦）、矩阵/增广教育台、草地地形。
- **P1：14 项**：屋顶、水面、树、岩石、天空盒、主元墙、棱镜、音频、VFX、UI 主题等。
- **P2：4 项**：装饰性远山、旗帜、粒子变体、低优先级音效。

完整字段见 `MissingAssets.json`。当前策略：

1. 角色先用程序化占位：胶囊 NPC、球+环无人机、Label3D 名牌。
2. 教育台先用 SubViewport + 矩阵 UI + 现有 `eq.display-screen-01` / `int.holographic-projector-01` 组合。
3. 室外地形先用 `terrain.base` + 程序化草地材质 + 现有 `env.platform-01` / `env.wall-low-01`。
4. **不为了用现有素材而牺牲世界设计**；缺失项明确列入请求，不用“假装存在”的 assetId。

---

## 10. 可执行坐标与导航

### 10.1 出生点

| spawnId | 场景 | 位置 | 朝向 |
|---|---|---|---|
| `spawn.player.start` | `region.arrival-dock` | `[0, 0, 34]` | `[0,0,-1]` |
| `spawn.pivot.interior` | `interior.pivot-gallery` | `[10, 0, 0]` | `[-1,0,0]` |
| `spawn.clinic.interior` | `interior.equation-clinic` | `[0, 0, 8]` | `[0,0,-1]` |
| `spawn.observatory.interior` | `interior.invertibility-observatory` | `[-9, 0, 0]` | `[1,0,0]` |

### 10.2 传送门

| portalId | 名称 | 从 | 到 |
|---|---|---|---|
| `portal.pivot-entry` | 主元展厅东门 | `region.pivot-gallery [-22,0.3,6]` | `interior.pivot-gallery [10,0,0]` |
| `portal.pivot-exit` | 主元展厅出口 | `interior.pivot-gallery [11,0,0]` | `region.pivot-gallery [-22,0.3,6]` |
| `portal.clinic-entry` | 增广诊断院南门 | `region.equation-court [-24,0.6,-17]` | `interior.equation-clinic [0,0,8]` |
| `portal.clinic-exit` | 增广诊断院出口 | `interior.equation-clinic [0,0,8.8]` | `region.equation-court [-24,0.6,-17]` |
| `portal.observatory-entry` | 可逆性观测台西门 | `region.observatory-terrace [23,0.3,6]` | `interior.invertibility-observatory [-9,0,0]` |
| `portal.observatory-exit` | 可逆性观测台出口 | `interior.invertibility-observatory [-10,0,0]` | `region.observatory-terrace [23,0.3,6]` |

### 10.3 核心区高度

- 零化池：`x[-16,16]`、`z[-46,-38]`，水面 y=-0.8。
- 桥：`z[-46,-38]`，6 m 宽。
- 台阶：`z[-50,-46]`，y 0 → 1.6。
- 高台：`x[-12,12]`、`z[-60,-50]`，y=1.6。
- 终审台：`[0,1.6,-56]`；证据槽：`z=-58`。

### 10.4 导航

- 主路 7 m：南岸渡口 → 主元广场 → 主元大道北段 → 桥 → 台阶 → 核心。
- 支路 5 m：西支路、东支路、诊断院支路。
- 花园小径 3.5 m：花园主径、展厅—花园捷径；档案亭小径 3 m。
- 全部路径为 `NavigationMesh` 可烘焙的连续多边形；桥与台阶单独标记 `traversable`，门禁只锁传送门/任务，不锁地形。

---

## 11. Web 性能风险与预算

目标：Godot 4 Compatibility / Web，60 FPS 目标，30 FPS 底线。

| 项目 | 预算 | 风险 | 对策 |
|---|---:|---|---|
| 室外 draw calls | ≤180 | 54 个 GLB 重复摆放易超 | 重复模块用 `MultiMeshInstance3D`；同材质合批 |
| 室内 draw calls | ≤120 | 单室内家具多 | 只加载当前室内；退出卸载 |
| 可见 draw calls | ≤250 | 相机 ortho 24 可见范围大 | 区域剔除 + 距离剔除 |
| 三角面 | ≤150k | 低模，风险低 | 单资产 ≤1.3k；LOD 只给核心地标 |
| 纹理 | ≤1024、≤40 MB | Web 加载慢 | 图集；ASTC/ETC2 按平台 |
| 内存 | ≤220 MB | 三室内同时驻留 | 按需线程加载，退出释放 |
| 阴影 | 主光 1 盏，1024，距离 40 m | 全场景投影开销 | 只主光投影；室内用假阴影 |
| 后处理 | 禁用 SSAO / SSR / 体积雾 | Web 兼容性 | 只用 ACESFilmic + PCFSoft |
| 天空盒 | 1 张 2D 渐变 | 缺失资产 | 先用程序化渐变，P1 再换 |
| 音频 | 3 个总线（Music/SFX/VO） | 缺失音频 | 先静音占位，P1 补 |

**最大风险不是面数，而是“把 7 个区域 + 3 个室内一次性全加载”。** 必须按场景加载；主地图只保留室外与建筑外壳，进入建筑时切换到室内场景。

---

## 12. World Builder 交接

### 12.1 先做哪个竖切

不要一次做全 7 区域。最小可玩竖切（建议 2–3 天）：

1. `region.arrival-dock` + `region.central-plaza` + `region.pivot-gallery` 室外外壳。
2. `interior.pivot-gallery` 室内。
3. `quest.00` → `quest.01` → `act.01` → `act.02` → `assess.rank-record`。
4. 固定等距相机跟随、传送门、任务状态跨场景、地图碑/小地图。
5. 通过后再加信息花园、诊断院、观测台、核心。

### 12.2 场景树建议

```text
Main.tscn
├── WorldRoot
│   ├── OutdoorMap.tscn
│   │   ├── Terrain
│   │   ├── Paths
│   │   ├── Buildings (外壳)
│   │   ├── Landmarks
│   │   └── NPCs (室外)
│   └── InteriorSlot
│       ├── PivotGallery.tscn
│       ├── EquationClinic.tscn
│       └── InvertibilityObservatory.tscn
├── Player
├── IsometricCamera
├── UIRoot
│   ├── HUD
│   ├── QuestLog
│   ├── MapPanel
│   └── DialoguePanel
└── Autoload
    ├── WorldState
    ├── QuestState
    ├── LearningState
    └── SceneRouter
```

### 12.3 数据合同

- 世界空间：`WorldSpec-矩阵的秩.json`。
- 玩法：`npcs` / `quests` / `activities` / `interactables` / `portals` / `spawnPoints`。
- 教学：`learningMappings` / `knowledgePointCoverage` / `assessmentPlan`。
- 资产：`assetReferences` / `missingAssets` / `AssetMapping.csv`。
- 校验：`ValidationReport.json`（0 errors / 0 warnings）。

---

## 13. 未决问题（必须由你确认）

1. **运行时 P0**：按 Agent 2 规范应该新建/提供 Godot 4 工程；当前仓库是 Three.js + Vite，且没有 `project.godot`。  
   - 选项 A：新建 Godot 4 工程，按本 WorldSpec 实现。  
   - 选项 B：继续 Three.js，把本 WorldSpec 当作设计合同，重写 Three.js 的 world/runtime。  
   - 在这件事确认前，不应假装“Godot 版已经能跑”。
2. **主题是否接受**：“秩域 · 主元盆地”、7 区域、6 NPC、7 任务链是否继续沿用；如不接受，先改主题与命名，再改坐标。
3. **缺失资产**：26 项中 P0 的 6 个角色、教育台、草地是否接受程序化占位；还是先补资产再做竖切。
4. **GD / LD 对账**：本设计以 LD 为教学权威、GD 为交互骨架；是否确认这一取舍。
5. **开放度**：当前设计仍是“教学设施 + 主路/支路”的强引导结构；是否要再增加自由探索支线（例如花园碎片、观景台、隐藏档案），还是先把主线竖切跑通。

---

## 14. 交付清单

| 文件 | 说明 |
|---|---|
| `WorldDesign-矩阵的秩.md` | 本文件 |
| `WorldSpec-矩阵的秩.json` | 完整世界规格（7 区域、5 建筑、3 室内、6 NPC、7 任务、9 活动、23 交互物、6 传送门、54 资产引用、26 缺失资产、4 教学映射、7 KP、5 评估） |
| `MissingAssets.json` | 26 项缺失资产请求（P0 8 / P1 14 / P2 4） |
| `AssetMapping.csv` | 54 个 manifest 资产的映射表 |
| `ValidationReport.json` | 0 errors / 0 warnings |
| `maps/01-世界总览.png` | 世界总览 |
| `maps/02-区域关系.png` | 区域关系与解锁 |
| `maps/03-道路与连接.png` | 道路、桥、台阶、步行时间 |
| `maps/04-建筑布局.png` | 室内平面 + 建筑体块表 |
| `maps/05-NPC与任务.png` | NPC 与任务落点 |
| `maps/06-教学目标映射.png` | 教学目标 → 空间 → NPC → 活动 → 评估 |
| `maps/07-等距概念图.png` | 等距气氛概念图（辅助） |

---

## 附：本次规划书清理记录

按你的要求，规划书只保留 3 份核心：

1. `world-design/01-chapter-spec.md` —— 章节 → 岛屿/路径/门禁/幕的结构契约。
2. `world-design/02-world-spec.md` —— 单岛空间/实体/交互/评估契约。
3. `矩阵的秩-三场景规划与候选.md` —— 具体 3 岛 + 桥/电梯/步道/传送门过渡 + 90 分钟故事线。

其余 54 个 md（规划、测试、验收报告、旧 README、`assets/reports` 等）已删除；删除前已打包到 `md-backup-20261206.zip`，需要恢复可从备份解压。`world-design-app/README.md`、`assets/**` 的 README/CREDITS/LICENSES、`.agents/skills/**` 未动，因为它们是运行/许可/技能包文档，不属于“规划书”。
