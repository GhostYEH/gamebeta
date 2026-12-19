# ChapterSpec：章节骨架契约

> 版本：1.0.0  
> 机器校验：`schemas/chapter-spec.schema.json`  
> 示例：`examples/matrix-chapter.json`

## 0. 一句话定义

ChapterSpec 是**一个章节在生成任何岛屿之前必须冻结的骨架**。它把“教什么、为什么教、按什么顺序教、每个岛负责什么、美术和故事长什么样、预算多少”一次性写死，之后所有并行 worker 只读它、不改它。

它解决的不是“生成”问题，而是**并发一致性问题**：如果八个岛各自决定画风、坐标、命名和故事，最后一定拼不成一个世界。

---

## 1. 谁生产、谁消费

| 角色 | 对 ChapterSpec 的权限 |
|---|---|
| 课程规划器（大纲步骤） | 写入 `meta`、`goals`、`knowledge`、`pedagogy` |
| 评估设计（可并入大纲步骤） | 写入 `pedagogy.assessmentPlan` 的四个桶 |
| 世界圣经步骤 | 写入 `worldBible` |
| 地图步骤 | 写入 `worldMap`、`islandBriefs`、`assetRegistry` |
| 预算步骤 | 写入 `budgets`、`qaPlan` |
| 人工审核 | 写入 `approvals`，把 `meta.status` 从 `draft` 推到 `frozen` |
| 岛屿 worker | **只读**。只能读取与自己 `islandId` 对应的 `islandBrief`、相关知识点、`worldBible`、共享资产和 schema |
| 整合器 | **只读**。按 schema 和 `worldMap` 校验所有 `WorldSpec` |

硬规则：**ChapterSpec 冻结后，岛屿 worker 没有任何写权限。** 如果某个岛发现契约有问题，只能在 `provenance.unresolved` 中登记，由骨架层决定是否升版本、是否让受影响的岛重跑。

---

## 2. 顶层结构

```text
ChapterSpec
├─ schemaVersion                 契约版本，当前 1.0.0
├─ chapterId                     章节 ID，例如 chap.matrix
├─ meta                          元数据：标题、学科、受众、时长、难度、版本、状态
├─ goals                         持久理解、核心问题、迁移目标、学习目标
├─ knowledge                     知识点数组 + 知识图谱边
├─ pedagogy                      主教学法、辅助教学法、评估蓝图
├─ worldBible                    美术方向、叙事、命名、技术约束、风格锚点
├─ worldMap                      岛屿、路径、门禁、幕、连通性
├─ islandBriefs                  每岛一份的冻结任务书
├─ assetRegistry                 共享资产目录
├─ budgets                       桌面/移动/单岛预算、生成上限
├─ qaPlan                        视口、截图状态、指标、阈值
├─ approvals                     G0–G6 门禁的审批记录
└─ provenance                    来源、生成者、审核者、置信度、变更日志
```

---

## 3. `meta`：元数据

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `title` | string(1–200) | 是 | 章节标题，写“学完能做什么”，不写“第一章” |
| `subtitle` | string(1–200) | 否 | 一句话副标题 |
| `subjectArea` | enum | 是 | 学科大类，仅用于检索和统计，**不直接决定教学法** |
| `discipline` | string(≤80) | 否 | 更细的学科名，例如“线性代数”“计算机组成原理” |
| `audience.level` | enum | 是 | `k12-primary`、`k12-junior`、`k12-senior`、`undergraduate`、`graduate`、`professional`、`lifelong` |
| `audience.priorKnowledge` | string[] | 是 | 先备知识清单，空数组表示零基础 |
| `audience.context` | string(≤300) | 否 | 学习场景，例如“课后自学”“课堂配套”“企业培训” |
| `language` | BCP47 | 是 | 例如 `zh-CN`、`en-US` |
| `estimatedMinutes` | int(1–1200) | 是 | 整章预计时长，包含岛屿探索和评估 |
| `difficulty` | int(1–5) | 是 | 1 入门、3 本科核心、5 研究生/专业 |
| `version` | semver | 是 | 章节契约版本，例如 `1.0.0` |
| `status` | enum | 是 | `draft`、`in-review`、`approved`、`frozen`、`superseded` |
| `createdAt` / `updatedAt` | ISO8601 Z | 是 | 时间戳 |

### 3.1 `subjectArea` 的 14 个分类

`mathematics`、`natural-science`、`engineering`、`computer-science`、`medicine-health`、`business-economics`、`law-politics`、`humanities-history`、`language-literature`、`arts-design`、`education-psychology`、`vocational-technical`、`interdisciplinary`、`other`。

**重要**：这 14 个分类只用于元数据。决定世界形态的是 `knowledge.points[].type` 和 `pedagogy.primaryMethod`。同一门“数学”可以是 `lecture-style`，也可以是 `deep-interactive`。

---

## 4. `goals`：目标层

### 4.1 字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `enduringUnderstandings` | string[] | 持久理解。学完很久以后还应该记得的 3–5 句话 |
| `essentialQuestions` | string[] | 核心问题。没有唯一答案、能反复追问的问题 |
| `transferTargets[]` | object[] | 迁移目标：`id`、`statement`、`distance`（near/mid/far）、`evidence` |
| `learningObjectives[]` | object[] | 可观察的学习目标：`id`、`statement`、`bloom`、`transferDistance`、`knowledgePointIds`、`evidenceIds` |

### 4.2 写法约束

- `enduringUnderstandings` 必须是**命题**，不是名词短语。  
  好：“矩阵不是数字表格，而是对空间的一种线性改造。”  
  差：“矩阵的定义。”
- `essentialQuestions` 必须能引发推理，不是填空。  
  好：“为什么有些变换会丢失信息，有些不会？”  
  差：“行列式是什么？”
- `learningObjectives` 必须能被一个动作验证：解释、预测、求解、搭建、迁移、教别人。
- `bloom` 只允许：`remember`、`understand`、`apply`、`analyze`、`evaluate`、`create`。
- 每个目标至少绑定一个 `knowledgePointIds` 元素和一个 `evidenceIds` 元素；否则它不是目标，是愿望。

---

## 5. `knowledge`：知识点与图谱

### 5.1 知识点字段

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `id` | dotted id | 是 | 例如 `kp.matrix.determinant` |
| `title` | string(1–200) | 是 | 知识点名称 |
| `type` | enum | 是 | 知识形态，9 类，见下表 |
| `bloom` | enum | 是 | 目标认知层级 |
| `difficulty` | int(1–5) | 是 | 难度 |
| `importance` | enum | 是 | `core`、`supporting`、`optional` |
| `thresholdConcept` | boolean | 是 | 是否阈值概念；为 true 必须完整 3D 化 |
| `estimatedMinutes` | int(1–180) | 是 | 单点预计时长 |
| `prerequisites` | id[] | 是 | 前置知识点；必须存在于同一章节 |
| `misconceptions[]` | object[] | 是 | 常见误解：`id`、`statement`、`correction`、`diagnosticPrompt` |
| `evidence[]` | object[] | 是 | 可观察证据：`id`、`type`、`prompt`、`successCriteria` |
| `realWorldAnchors` | string[] | 是 | 现实锚点，至少一个 |
| `representation` | enum | 是 | 主要表征：`symbolic`、`visual`、`spatial`、`procedural`、`narrative`、`quantitative` |
| `worldAffordance` | object | 是 | 空间 affordance，见 5.3 |

### 5.2 九种知识形态

| `type` | 定义 | 典型学科例子 | 首选世界语法 | 推荐交互原语 |
|---|---|---|---|---|
| `structure` | 由部件、层级、边界构成 | CPU、细胞、操作系统 | `district` / `observatory` | `inspect`、`disassemble`、`assemble`、`zoom` |
| `process` | 有步骤、循环、状态转移 | 算法、协议、代谢 | `workshop` / `laboratory` | `route`、`trace`、`step-through`、`run` |
| `relation` | 输入到输出的映射、变换 | 线性代数、函数 | `laboratory` / `studio` | `set-parameter`、`compare`、`predict` |
| `parameter` | 公式、变量、调参、敏感性 | 物理、统计 | `laboratory` | `set-parameter`、`measure`、`run` |
| `procedure` | 有工具、工序、安全边界的操作 | 实验、维修、临床 | `job-site` | `order`、`repair`、`measure`、`quiz-gate` |
| `memory` | 术语、事实、时间线、分类 | 语言、历史、生物分类 | `memory-palace` / `bazaar` / `theater` | `collect`、`match`、`order`、`quiz-gate` |
| `argument` | 前提、推理、反驳、证明 | 逻辑、几何证明、法学 | `debate-hall` / `archive` | `connect`、`classify`、`dialogue-choice`、`teach-back` |
| `affect` | 态度、情绪、价值观、关系 | 社会情感学习、职业伦理 | `theater` / `studio` | `dialogue-choice`、`reflect`、`teach-back` |
| `metacognition` | 学习策略、自我监控、反思 | 学习方法、元认知 | `training-ground` / `memory-palace` | `predict`、`reflect`、`teach-back` |

规则：

1. 一个知识点只能有一个主 `type`；混合形态拆成多个点，用图谱边连接。
2. `type` 决定首选语法，但不是强制；如果 `worldAffordance.rationale` 能说明理由，可以换语法。
3. `spatializable: false` 的知识点不得强行做成 3D 岛；应降级为展板、对话、 quiz 或文字节点，挂在某个岛内。
4. `thresholdConcept: true` 的知识点必须获得完整 3D 处理，不能只做路牌。

### 5.3 `worldAffordance`

| 字段 | 说明 |
|---|---|
| `spatializable` | 是否值得空间化。false 时世界层只做承载，不硬造隐喻 |
| `preferredGrammar` | 15 种世界语法之一 |
| `interactionPrimitives` | 推荐交互原语，来自 30 种原语库 |
| `rationale` | 为什么这个知识点适合这种空间/交互。**必须写，不能空** |

### 5.4 知识图谱边

| `relation` | 含义 | 世界层用法 |
|---|---|---|
| `prerequisite` | 前置依赖 | 变成路径方向或门禁条件 |
| `part-of` | 组成关系 | 变成岛内分区或建筑层级 |
| `contrasts-with` | 对比关系 | 变成并置展台或双岛对照 |
| `exemplifies` | 例证关系 | 变成案例展厅 |
| `applies-to` | 应用关系 | 变成迁移任务或外部出口 |
| `causes` | 因果关系 | 变成可操作的因果链 |
| `precedes` | 时序先后 | 变成路径顺序 |
| `generalizes` | 一般化 | 变成高处/俯瞰视角 |
| `special-cases` | 特例 | 变成支路或隐藏房间 |
| `represents` | 表征关系 | 变成符号与实体的映射装置 |

`strength` 取 `hard` 或 `soft`：`hard` 缺失会阻塞，`soft` 只提示。`prerequisite` 边默认 `hard`，且整张图必须无环。

### 5.5 误解（misconception）

每个误解必须包含：

- `statement`：学生实际会怎么说（用学生语言，不用教材语言）。
- `correction`：正确的心理模型，不是一句“错”。
- `diagnosticPrompt`：一个能暴露该误解的具体问题或操作。

世界层应当把误解变成**可触发的错误路径**，而不是只在 quiz 里考一次。例如“矩阵乘法可交换”的误解，可以设计成两台变换装置顺序互换后城市形态不同，让玩家亲眼看到差异。

---

## 6. `pedagogy`：教学法路由

### 6.1 十二种主方法

| `primaryMethod` | 适合的学习目标 | 世界语法倾向 | 页面/站点节奏 |
|---|---|---|---|
| `lecture-style` | 理解、系统讲解、大师课 | 博物馆 / 天文台 | 长讲解 + 少量互动，4–5 页一个 quiz |
| `workshop-style` | 会做、产出作品 | 工坊 | 概念 → 动手，约每两页一个练习 |
| `deep-interactive` | 有机制、变量、结构可操作 | 实验室 | 一页一机制，交互类型必须变化 |
| `vocational` | 职业任务、工序、安全 | 作业现场 | 任务简报 → 工序 → GO/STOP 判断 |
| `deep-research` | 依赖实时外部事实 | 档案馆 | 先调研、建 claim-source 账本，再规划 |
| `feynman-learning` | 以教代学、暴露理解缺口 | 讲解台 | 先讲 → 找最小缺口 → 苏格拉底式重建 |
| `spiral-curriculum` | 同一概念多轮复现、逐层加深 | 螺旋塔 | 同一概念在不同复杂度/表征重现 |
| `understanding-by-design` | 迁移性理解、逆向设计 | 从终点倒推的群岛 | 先定表现性证据，再设计学习体验 |
| `zone-of-proximal-development` | 习题课、诊断性练习 | 训练场 | 独立诊断 → 针对性复习 → 支架练习 → 新独立检查 |
| `k12-core-literacy-planning` | 课标、核心素养、真实情境 | 任务群世界 | 真实任务 + 表现性评价 |
| `social-emotional-learning` | 情绪、合作、韧性 | 剧场 / 关系网络 | 作为并行目标挂在学科上 |
| `learning-to-learn` | 检索练习、自我解释、监控理解 | 元认知面板 | 作为并行目标，不单独成岛 |

### 6.2 选择规则

1. **先看目标动词，不看学科名。** “解释为什么”偏 `lecture-style`；“调参数看结果”偏 `deep-interactive`；“按工序完成”偏 `vocational`。
2. **一个章节只能有一个主方法。** 可以有 0–2 个辅助方法，但必须写清各自负责哪一段。
3. **`deep-research` 是前置门禁，不是并行方法。** 如果内容依赖当前事实，必须先调研并建来源账本，再进入 G2。
4. **`learning-to-learn` 和 `social-emotional-learning` 是并行目标**，不能替代主方法，只能挂在主方法上。
5. **方法必须能解释“为什么不是另一种”。** `rationale` 至少写 3 句：目标是什么、知识形态是什么、为什么另一种方法会失败。

### 6.3 评估蓝图

评估蓝图放在 `pedagogy.assessmentPlan` 的四个桶里：`diagnostic`、`formative`、`summative`、`transfer`。桶决定“什么时候用”，`type` 决定“用什么形式”。

| 字段 | 说明 |
|---|---|
| `id` | 例如 `asm.matrix.det-gate` |
| `type` | 10 种评估类型之一 |
| `knowledgePointIds` | 测哪些点 |
| `weight` | 0–1，章节总权重建议加和为 1 |
| `gate` | 是否作为门禁 |
| `description` | 任务描述与通过标准 |

评估类型：`diagnostic`、`formative-inline`、`gate-check`、`quiz`、`performance-task`、`transfer-task`、`teach-back`、`project`、`reflection`、`self-assessment`。

规则：每个 `core` 知识点至少有一个 `formative` 或 `gate-check`；每个 `transferTarget` 至少有一个 `transfer-task`；`summative` 不能只有选择题。

---

## 7. `worldBible`：世界圣经

### 7.1 `artDirection`

| 字段 | 必填 | 说明 |
|---|---|---|
| `style` | 是 | 一句话美术方向，例如“低饱和未来城市 + 高对比青色能量” |
| `references` | 是 | 参考作品/图像描述，3–8 条 |
| `palette[]` | 是 | 色板：`name`、`hex`、`role` |
| `lighting` | 是 | `key`、`fill`、`rim`、`ambient`、`mood` 各一句 |
| `scale` | 是 | `unit`、`humanHeight`、`islandRadiusMin/Max`、`worldUnitsPerMeter` |
| `camera` | 是 | `mode`、`fov`、`minDistance`、`maxDistance`、`height` |
| `materialRoles[]` | 是 | 共享材质角色：`name`、`description`、`baseMaterial`、`roughness`、`metalness`、`emissive` |
| `postProcessing` | 是 | `bloom`、`vignette`、`grain`、`chromaticAberration`、`motionBlur`、`toneMapping`、`exposure` |

色板 `role` 必须覆盖：`background`、`terrain`、`structure`、`accent`、`hazard`、`reward`、`signal`、`text`、`shadow`。缺一个，岛屿 worker 就会自己发明一个。

材质角色建议至少 6 个：`bodyPrimary`、`bodySecondary`、`trim`、`hazard`、`reward`、`emissiveSignal`。玻璃、地面接触、贴花可选。

### 7.2 `narrative`

| 字段 | 说明 |
|---|---|
| `premise` | 世界前提：玩家是谁、世界出了什么问题、为什么要走完这些岛 |
| `tone` | 语气：冷峻、温暖、荒诞、纪实、史诗…… |
| `protagonistRole` | 玩家身份，例如“复原师”“检修员”“见习译码师” |
| `antagonistForce` | 对抗力量，可以是人、系统、时间、熵增 |
| `rules` | 世界规则，3–8 条。故事不能违反的硬设定 |
| `forbidden` | 叙事禁忌：不能出现的桥段、不能歪曲的概念 |
| `acts[]` | 幕：`id`、`title`、`beat`、`goal` |

**故事只负责动机和记忆钩子，不负责解释机制。** 如果一句故事台词在解释数学，它必须同时被机制验证，否则删掉。

### 7.3 `naming`

| 字段 | 说明 |
|---|---|
| `islandPattern` | 岛名模式，例如“{功能}之{地貌}” |
| `entityPattern` | 实体命名模式，例如“{概念}-{角色}” |
| `gatePattern` | 门禁命名模式 |
| `language` | 命名语言 |

命名规则要能防止八个 worker 各起一套名字。建议所有 ID 用英文点分，显示名用目标语言，两者在 brief 里成对出现。

### 7.4 `technical`

| 字段 | 固定值/范围 | 说明 |
|---|---|---|
| `engine` | `three.js` | 固定 |
| `threeVersion` | 例如 `^0.184.0` | 与渲染器一致 |
| `moduleFormat` | `esm` / `iife` / `umd` | 推荐 `esm` |
| `targetPlatforms` | `desktop`、`tablet`、`mobile` | 至少桌面 + 移动 |
| `dprCap` | 1–3 | 桌面 2，移动 1.5 |
| `renderBudget` | 见 7.5 | 单岛预算不得超过全局预算 |
| `assetFormats` | glb/gltf/fbx/obj/png/jpg/webp/ktx2/wav/mp3/ogg | 只允许列出的格式 |
| `coordinateSystem` | `three-y-up-right-handed` | 固定 |
| `units` | `meters` / `abstract` | 抽象空间也要声明 |
| `sceneFormatVersion` | 例如 `1.0` | 场景图格式版本 |

### 7.5 渲染预算

| 指标 | 桌面 | 移动 | 单岛上 upper bound |
|---|---:|---:|---:|
| draw calls | ≤300 | ≤150 | ≤120 |
| triangles | ≤750k | ≤300k | ≤250k |
| geometries | ≤300 | ≤200 | ≤120 |
| textures | ≤60 | ≤40 | ≤24 |
| texture memory | ≤256 MB | ≤128 MB | ≤64 MB |
| materials | ≤80 | ≤50 | ≤30 |
| shadow-casting lights | ≤2 | ≤1 | ≤1 |
| shadow map size | ≤2048 | ≤1024 | ≤1024 |
| DPR cap | 2 | 1.5–2 | — |
| post passes | ≤2 | 0–1 | ≤2 |
| VFX draw calls | ≤45 | ≤20 | ≤20 |
| dynamic point lights | ≤3 | 0–1 | ≤2 |
| transparent overdraw layers | ≤3 | ≤1–2 | ≤2 |

超预算必须写 `over-with-waiver` 并说明理由；`over-blocking` 不允许进入整合。

### 7.6 `styleAnchors` 与 `forbidden`

- `styleAnchors`：3–5 张校准图或参考截图，带 `id`、`path`、`description`。岛屿 worker 必须对照锚点，不得自由发挥。
- `forbidden`：明确禁止的做法，例如“禁止用发光圆环代替建模”“禁止纯黑背景”“禁止把 UI 做成科幻 HUD 除非章节主题允许”。

---

## 8. `worldMap`：群岛地图

### 8.1 岛屿

| 字段 | 说明 |
|---|---|
| `id` | `isl.matrix.det-plaza` |
| `title` | 显示名 |
| `briefId` | 对应的 `islandBrief` |
| `grammar` | 15 种语法之一 |
| `actId` | 属于哪一幕 |
| `position` | 世界坐标，必须与相邻岛保持合理距离 |
| `radius` | 岛半径，必须在 `scale.islandRadiusMin/Max` 内 |
| `biome` | `urban`、`industrial`、`nature`、`space`、`abstract`、`interior`、`underwater`、`historical` |
| `knowledgePointIds` | 本岛覆盖的知识点 |
| `difficulty` | 1–5 |
| `estimatedMinutes` | 1–180 |
| `entryGateId` / `exitGateId` | 入口/出口门禁 |
| `optional` | 是否可选支线 |
| `status` | `planned`、`briefed`、`building`、`built`、`validated`、`gapped` |

### 8.2 路径

| 字段 | 说明 |
|---|---|
| `id` | `path.city-det` |
| `from` / `to` | 岛 ID |
| `type` | `walk`、`bridge`、`cable`、`portal`、`elevator`、`boat`、`stairs` |
| `bidirectional` | 是否可回头 |
| `travelSeconds` | 通行时间；超过 45 秒要考虑传送或加速 |
| `narrativeCue` | 路上的一句话引导 |
| `gateId` | 这条路是否被门禁锁住 |
| `prerequisiteKpIds` | 通过这条路前应掌握的点 |

路径不是装饰，它承担三件事：**前置关系可视化、节奏控制、故事过渡**。如果两条岛之间没有知识依赖，也没有故事过渡，就不要修路，直接做传送门。

### 8.3 门禁

| 字段 | 说明 |
|---|---|
| `id` | `gate.matrix.det` |
| `type` | `knowledge-check`、`item`、`story`、`time`、`optional`、`mastery` |
| `condition` | 人类可读条件，例如“在面积网格上正确预测 3 次缩放倍数” |
| `assessmentRef` | 对应评估 ID |
| `failureBehavior` | `block`、`loop-hint`、`teleport-back`、`allow-with-warning` |
| `unlockMessage` | 打开时的叙事反馈 |

门禁必须“可诊断”：失败时告诉学习者缺什么，而不是只说“再试一次”。`mastery` 门禁应支持降难度重试，不能把学习者卡死。

### 8.4 幕

| 字段 | 说明 |
|---|---|
| `id` / `title` | 幕 ID 与标题 |
| `beat` | 9 种故事节拍 |
| `islandIds` | 这一幕包含的岛 |
| `goal` | 这一幕的学习/叙事目标 |
| `entryState` / `exitState` | 进入和离开时的世界状态，用于跨岛接力 |

### 8.5 连通性

`connectivity.validated` 必须为 true 才能通过 G2 门禁、进入 G2.5 灰盒。`checks` 至少记录：

- 从 `startIslandId` 出发，忽略门禁条件，能否到达所有非可选岛。
- 从 `startIslandId` 出发，考虑门禁条件，是否存在至少一条通关路径到 `finaleIslandId`。
- 是否存在孤立岛、死胡同、无法回头的单向门。
- 每条路径的两端是否存在。
- 每个门禁是否可达。

---

## 9. `islandBriefs`：每岛任务书

这是并行 worker 唯一能看到的“任务边界”。它必须自包含到：一个不知道整章上下文的 worker，只读这份 brief 也能做出符合要求的岛。

| 字段 | 说明 |
|---|---|
| `islandId` / `chapterId` | 绑定关系 |
| `title` / `oneLine` | 岛名与一句话目标 |
| `grammar` | 世界语法 |
| `actId` / `order` | 属于哪一幕、全章第几站 |
| `knowledgePointIds` | 本岛负责的知识点 |
| `objectiveIds` | 本岛支撑的学习目标 |
| `entryState` | 玩家进岛时的状态：已知什么、带着什么、以什么身份 |
| `exitState` | 玩家离岛时必须达到的状态：能做什么、拿到什么、故事推进到哪 |
| `storyBeat` | `type`、`goal`、`obstacle`、`stakes`、`reveal` |
| `mapSlot` | 位置、半径、生物群系、邻居 |
| `allowedPrimitives` | 只允许使用的交互原语，防止 worker 自创机制 |
| `requiredAssessments` | 必须包含的评估：`blueprintId`、`type`、`gate` |
| `sharedAssetRefs` | 必须复用的共享资产 ID |
| `budget` | 单岛渲染预算 |
| `interfaceContract` | 场景格式版本、入口 socket、出口 socket、必须导出的清单 |
| `forbidden` | 本岛明确禁止的做法 |
| `qaCaptures` | 必须产出的截图状态 |

### 9.1 入口/出口 socket

每个岛必须声明：

- `entrySocket`：玩家从哪条路径进来，出生点/朝向/初始镜头。
- `exitSocket`：玩家从哪条路径出去，离开时的位置/朝向。

整合器只认 socket，不认自由坐标。没有 socket 的岛不允许进入整合。

### 9.2 `requiredExports`

每个岛至少导出：

- `scene-graph`：实体、变换、材质引用
- `navigation-mesh`：可行走区域
- `interaction-manifest`：交互与评估绑定
- `assessment-manifest`：题目、评分、反馈
- `telemetry-manifest`：事件与学习信号
- `asset-manifest`：本地资产与请求
- `qa-manifest`：截图与检查结果

---

## 10. `assetRegistry`：共享资产目录

### 10.1 资产类型（14 类）

`model-3d`、`procedural-geometry`、`texture`、`skybox`、`decal`、`icon`、`ui-panel`、`audio-sfx`、`audio-music`、`audio-ambience`、`audio-voice`、`video`、`font-atlas`、`data-file`。

### 10.2 字段

| 字段 | 说明 |
|---|---|
| `id` | 资产 ID |
| `type` | 14 类之一 |
| `description` | 语义描述，写“用来做什么”，不写“长什么样” |
| `reuseKey` | 去重键。语义相同、允许微调的资产必须同键 |
| `status` | `requested`、`generating`、`ready`、`failed`、`deprecated` |
| `priority` | `critical`、`high`、`normal`、`low` |
| `path` | 生成后的路径 |
| `license` | 许可证/来源 |
| `provenance` | 生成方式、模型、任务 ID |
| `budgetKB` | 体积上限 |
| `variants` | 变体，例如 `day`、`night`、`damaged` |
| `tags` | 检索标签 |

### 10.3 去重规则

1. 先按 `reuseKey` 合并；同键只生成一次。
2. 同键但需要不同变体时，用 `variants`，不新建资产。
3. 只有语义确实不同才新建 `reuseKey`。
4. 每个岛 worker 只能“请求”资产，不能直接调用生成 API；资产生成由中央队列完成。

---

## 11. `budgets`：全局预算

| 字段 | 说明 |
|---|---|
| `desktop` / `mobile` | 全章渲染预算 |
| `perIsland` | 单岛上 upper bound |
| `maxTotalGenerationMinutes` | 整章生成墙钟上限 |
| `maxAssetCount` | 整章资产数量上限 |

单岛预算的所有字段必须 ≤ 全局对应字段；否则在 G2 直接拒绝。

---

## 12. `qaPlan`：验收计划

### 12.1 视口

至少两个：

- `desktop`：1440×900，DPR 2
- `mobile`：390×844，DPR 3（实际按 1.5–2 渲染）

可选 `tablet`：1024×768，DPR 2。

### 12.2 截图状态

每个岛至少覆盖：`entry`、`idle`、`interaction-success`、`interaction-failure`、`gate-open`、`gate-closed`、`exit`、`reduced-motion`。

### 12.3 指标

至少包含：`nonblank-pixel-ratio`、`color-entropy`、`edge-density`、`luminance-contrast`、`fps`、`draw-calls`、`triangles`、`texture-memory`、`load-time`、`interaction-latency`、`contrast-ratio`、`touch-target-size`。

### 12.4 阈值

建议初始值：

| 指标 | 阈值 |
|---|---:|
| nonblank-pixel-ratio | ≥ 0.92 |
| color-entropy | ≥ 4.0 |
| edge-density | ≥ 0.06 |
| luminance-contrast | ≥ 0.35 |
| fps（桌面） | ≥ 50 |
| fps（移动） | ≥ 30 |
| draw-calls（单岛） | ≤ 120 |
| triangles（单岛） | ≤ 250k |
| load-time | ≤ 8s |
| interaction-latency | ≤ 150ms |
| contrast-ratio | ≥ 4.5 |
| touch-target-size | ≥ 44px |

阈值可以按章节调整，但必须在 G0 写死，不能生成完再改。

---

## 13. `approvals` 与 `provenance`

### 13.1 七道门禁

| 门禁 | 时机 | 谁批 | 不通过会怎样 |
|---|---|---|---|
| `G0-brief` | 需求澄清后 | 用户/教研 | 不进入大纲生成 |
| `G1-outline` | 大纲完成后 | 用户/教研 | 不进入世界圣经 |
| `G2-map` | 地图完成后 | 用户/教研/技术 | 不进入灰盒与 brief |
| `G3-blockout` | 灰盒完成后 | 用户/技术 | 不进入美术细化 |
| `G4-island-acceptance` | 每个岛自检后 | 技术/教研 | 该岛打回或标 gap |
| `G5-integration` | 整合校验后 | 技术 | 不进入发布 |
| `G6-release` | 发布前 | 用户/教研 | 不发布 |

### 13.2 来源与置信度

- `sources[]`：`id`、`title`、`url`、`accessedAt`。事实依赖型章节必须非空。
- `generatedBy`：生成器/模型/流程版本。
- `reviewedBy`：人工审核者列表。
- `confidence`：`low`、`medium`、`high`。没有人工审核不得标 `high`。
- `assumptions[]`：所有未经验证但影响设计的假设。
- `changeLog[]`：版本、日期、摘要。

---

## 14. 二十条硬性不变量

这些是整合器**必须自动检查**的；任何一条失败，ChapterSpec 不得进入 `frozen`。

1. 所有 `id` 唯一，且符合点分小写格式。
2. 每个知识点的 `prerequisites` 都指向存在的知识点。
3. `prerequisite` 子图无环。
4. 每个知识点至少有一个 `evidence`。
5. 每个 `learningObjective` 的 `knowledgePointIds` 和 `evidenceIds` 都能解析。
6. 每个非可选知识点至少出现在一个岛里。
7. 每个岛都有对应的 `islandBrief`，每个 brief 都有对应的岛。
8. 每个岛的 `knowledgePointIds` 是章节知识点的子集。
9. 每个岛的 `entryGateId` / `exitGateId` 都存在。
10. `startIslandId` 和 `finaleIslandId` 存在，且从起点可达所有非可选岛。
11. 每条路径的两端都是存在的岛，且没有自环。
12. 每个 `act.islandIds` 都是岛的子集，每个岛的 `actId` 都存在。
13. 每个 `assessmentBlueprint` 的知识点都存在；`gate: true` 的蓝图至少被一个门禁引用。
14. `worldBible.artDirection.palette` 覆盖全部 9 种角色。
15. `worldBible.artDirection.materialRoles` 至少 6 个，且名称唯一。
16. 每个 `islandBrief.sharedAssetRefs` 都在 `assetRegistry` 中。
17. 每个 `islandBrief.allowedPrimitives` 非空，且属于 30 种原语库。
18. 每个 `islandBrief.interfaceContract.requiredExports` 至少包含 `scene-graph` 和 `asset-manifest`。
19. 每个岛的 `qaCaptures` 至少覆盖 `entry`、`interaction-success`、`exit`，且包含一个移动视口。
20. 所有文本字段不得包含密钥、token、私有 URL；`provenance.sources` 在事实依赖型章节中非空。

补充的软约束（建议自动警告，不阻塞）：

- 单岛 `estimatedMinutes` 之和不应超过章节 `estimatedMinutes` 的 1.3 倍。
- 相邻岛的 `grammar` 不应完全相同。
- 连续三个岛的 `difficulty` 不应完全相同。
- 每个 `act` 至少有一个 `gate`。
- `optional` 岛不应超过总数的 30%。

---

## 15. 版本与变更管理

### 15.1 版本号

- `major`：知识点集合、岛的数量/拓扑、世界语法发生不兼容变化。
- `minor`：新增岛、新增评估、调整故事幕、替换美术方向。
- `patch`：文案、颜色、预算微调、bug 修复。

### 15.2 失效规则

| 变更 | 必须重跑 |
|---|---|
| `knowledge.points` 变化 | 大纲 → 地图 → 受影响岛屿 → 整合 |
| `worldBible` 变化 | 所有岛屿 → 整合 |
| `worldMap` 拓扑变化 | 受影响岛屿及相邻岛屿 → 整合 |
| `islandBrief` 变化 | 该岛 → 整合 |
| `assetRegistry` 合同变化 | 引用该资产的岛 → 整合 |
| `schema` 变化 | 全量校验；不兼容时升 major |

### 15.3 冻结

`meta.status = frozen` 必须同时满足：

- G1 和 G2 均为 `approved`。
- 二十条硬性不变量全部通过。
- `approvals` 中至少有一条人工审批记录。
- 所有 `knowledgePoint` 的 `worldAffordance.rationale` 非空。

---

## 16. 最小示例骨架

```json
{
  "schemaVersion": "1.0.0",
  "chapterId": "chap.matrix",
  "meta": {
    "title": "矩阵与线性变换",
    "subjectArea": "mathematics",
    "discipline": "线性代数",
    "audience": { "level": "undergraduate", "priorKnowledge": ["向量", "坐标系"] },
    "language": "zh-CN",
    "estimatedMinutes": 90,
    "difficulty": 3,
    "version": "1.0.0",
    "status": "draft",
    "createdAt": "2026-12-05T08:00:00Z",
    "updatedAt": "2026-12-05T09:00:00Z"
  },
  "goals": {
    "enduringUnderstandings": ["矩阵是对空间的一种线性改造，而不是一张数字表格。"],
    "essentialQuestions": ["为什么有些变换会丢失信息，有些不会？"],
    "transferTargets": [
      {
        "id": "tr.matrix.graphics",
        "statement": "能把二维变换矩阵迁移到图形学中的缩放、旋转、错切。",
        "distance": "far",
        "evidence": "在陌生图形场景中选出正确的变换矩阵。"
      }
    ],
    "learningObjectives": [
      {
        "id": "obj.matrix.det",
        "statement": "能预测一个 2×2 矩阵对单位正方形面积的缩放倍数。",
        "bloom": "apply",
        "transferDistance": "near",
        "knowledgePointIds": ["kp.matrix.determinant"],
        "evidenceIds": ["ev.matrix.det-predict"]
      }
    ]
  },
  "knowledge": {
    "points": [
      {
        "id": "kp.matrix.determinant",
        "title": "行列式：面积的缩放倍数",
        "type": "parameter",
        "bloom": "apply",
        "difficulty": 3,
        "importance": "core",
        "thresholdConcept": true,
        "estimatedMinutes": 15,
        "prerequisites": ["kp.matrix.definition"],
        "misconceptions": [
          {
            "id": "mis.matrix.det-negative",
            "statement": "行列式为负只是算错了。",
            "correction": "负值表示变换翻转了平面的定向。",
            "diagnosticPrompt": "把单位正方形变成镜像后，行列式是多少？"
          }
        ],
        "evidence": [
          {
            "id": "ev.matrix.det-predict",
            "type": "predict",
            "prompt": "给定一个 2×2 矩阵，预测单位正方形面积会变成几倍。",
            "successCriteria": ["预测值与 |det| 一致", "能解释符号的含义"]
          }
        ],
        "realWorldAnchors": ["图像缩放", "物理中的面积元变换"],
        "representation": "visual",
        "worldAffordance": {
          "spatializable": true,
          "preferredGrammar": "laboratory",
          "interactionPrimitives": ["set-parameter", "measure", "compare"],
          "rationale": "面积变化必须被看见，单靠符号推导无法建立直觉。"
        }
      }
    ],
    "graph": {
      "edges": [
        {
          "from": "kp.matrix.definition",
          "to": "kp.matrix.determinant",
          "relation": "prerequisite",
          "strength": "hard"
        }
      ]
    }
  },
  "pedagogy": {
    "primaryMethod": "deep-interactive",
    "secondaryMethods": ["lecture-style"],
    "rationale": "本章的核心是空间变换，必须让学习者调参数、看结果；定义和符号只在开场和收束时讲。",
    "assessmentPlan": {
      "diagnostic": [],
      "formative": [],
      "summative": [],
      "transfer": []
    }
  },
  "worldBible": {
    "artDirection": {
      "style": "低饱和未来城市 + 青色能量线",
      "references": ["镜之边缘的建筑体块", "Tron 的光带"],
      "palette": [
        { "name": "night", "hex": "#0a0a1a", "role": "background" },
        { "name": "concrete", "hex": "#2a2f3a", "role": "terrain" },
        { "name": "steel", "hex": "#4a5568", "role": "structure" },
        { "name": "cyan", "hex": "#18e0ff", "role": "accent" },
        { "name": "amber", "hex": "#ffb020", "role": "hazard" },
        { "name": "green", "hex": "#3ddc97", "role": "reward" },
        { "name": "white", "hex": "#f5f7ff", "role": "signal" },
        { "name": "ink", "hex": "#e8ecf7", "role": "text" },
        { "name": "shadow", "hex": "#05060a", "role": "shadow" }
      ],
      "lighting": {
        "key": "冷白顶光，定义体块",
        "fill": "低强度环境光，保证暗部可读",
        "rim": "青色边缘光，剥离建筑与背景",
        "ambient": "深蓝半球光",
        "mood": "冷静、精确、略带压迫"
      },
      "scale": {
        "unit": "meter",
        "humanHeight": 1.7,
        "islandRadiusMin": 20,
        "islandRadiusMax": 40,
        "worldUnitsPerMeter": 1
      },
      "camera": {
        "mode": "third-person",
        "fov": 60,
        "minDistance": 2,
        "maxDistance": 12,
        "height": 2.2
      },
      "materialRoles": [
        { "name": "bodyPrimary", "description": "主结构", "baseMaterial": "standard", "roughness": 0.6, "metalness": 0.1, "emissive": false },
        { "name": "bodySecondary", "description": "次结构", "baseMaterial": "standard", "roughness": 0.8, "metalness": 0.0, "emissive": false },
        { "name": "trim", "description": "边缘与导轨", "baseMaterial": "standard", "roughness": 0.3, "metalness": 0.8, "emissive": false },
        { "name": "hazard", "description": "危险提示", "baseMaterial": "standard", "roughness": 0.5, "metalness": 0.0, "emissive": true },
        { "name": "reward", "description": "可收集物", "baseMaterial": "standard", "roughness": 0.3, "metalness": 0.2, "emissive": true },
        { "name": "emissiveSignal", "description": "状态光带", "baseMaterial": "standard", "roughness": 0.4, "metalness": 0.0, "emissive": true }
      ],
      "postProcessing": {
        "bloom": true,
        "vignette": 0.25,
        "grain": 0.05,
        "chromaticAberration": false,
        "motionBlur": false,
        "toneMapping": "ACESFilmic",
        "exposure": 1.0
      }
    },
    "narrative": {
      "premise": "城市被未知的线性算子扭曲，玩家作为复原师，要逐个街区恢复被改变的空间。",
      "tone": "冷静、悬疑、精确",
      "protagonistRole": "复原师",
      "antagonistForce": "一个不断施加变换的匿名算子",
      "rules": ["每个街区只能通过施加变换恢复", "变换会保留或丢失维度", "故事不解释公式"],
      "forbidden": ["不能用魔法解释变换", "不能把行列式拟人化成怪物"],
      "acts": [
        { "id": "act.observe", "title": "看见变换", "beat": "setup", "goal": "理解矩阵是动作而不是表格" }
      ]
    },
    "naming": {
      "islandPattern": "{功能}之{地貌}",
      "entityPattern": "{概念}-{角色}",
      "gatePattern": "{概念}门",
      "language": "zh-CN"
    },
    "technical": {
      "engine": "three.js",
      "threeVersion": "^0.184.0",
      "moduleFormat": "esm",
      "targetPlatforms": ["desktop", "mobile"],
      "dprCap": 2,
      "renderBudget": {
        "drawCalls": 300,
        "triangles": 750000,
        "geometries": 300,
        "textures": 60,
        "textureMemoryMB": 256,
        "materials": 80,
        "shadowCastingLights": 2,
        "shadowMapSize": 2048,
        "dprCap": 2,
        "postPasses": 2,
        "vfxDrawCalls": 45,
        "dynamicPointLights": 3,
        "transparentOverdrawLayers": 3
      },
      "assetFormats": ["glb", "png", "webp", "wav"],
      "coordinateSystem": "three-y-up-right-handed",
      "units": "meters",
      "sceneFormatVersion": "1.0"
    },
    "styleAnchors": [
      {
        "id": "anchor.city",
        "path": "assets/anchors/city.png",
        "description": "体块关系、青色调、暗部可读性"
      }
    ],
    "forbidden": ["纯黑背景", "发光圆环代替建模", "无意义的科幻 HUD"]
  },
  "worldMap": {
    "islands": [],
    "paths": [],
    "gates": [],
    "acts": [],
    "startIslandId": "isl.matrix.transform-city",
    "finaleIslandId": "isl.matrix.eigen-avenue",
    "connectivity": { "validated": false, "checks": [] }
  },
  "islandBriefs": [],
  "assetRegistry": { "assets": [], "dedupePolicy": "reuse-key" },
  "budgets": {
    "desktop": { "drawCalls": 300, "triangles": 750000, "geometries": 300, "textures": 60, "textureMemoryMB": 256, "materials": 80, "shadowCastingLights": 2, "shadowMapSize": 2048, "dprCap": 2, "postPasses": 2, "vfxDrawCalls": 45, "dynamicPointLights": 3, "transparentOverdrawLayers": 3 },
    "mobile": { "drawCalls": 150, "triangles": 300000, "geometries": 200, "textures": 40, "textureMemoryMB": 128, "materials": 50, "shadowCastingLights": 1, "shadowMapSize": 1024, "dprCap": 2, "postPasses": 1, "vfxDrawCalls": 20, "dynamicPointLights": 1, "transparentOverdrawLayers": 2 },
    "perIsland": { "drawCalls": 120, "triangles": 250000, "geometries": 120, "textures": 24, "textureMemoryMB": 64, "materials": 30, "shadowCastingLights": 1, "shadowMapSize": 1024, "dprCap": 2, "postPasses": 2, "vfxDrawCalls": 20, "dynamicPointLights": 2, "transparentOverdrawLayers": 2 },
    "maxTotalGenerationMinutes": 40,
    "maxAssetCount": 80
  },
  "qaPlan": {
    "viewports": [
      { "id": "desktop", "width": 1440, "height": 900, "dpr": 2, "platform": "desktop" },
      { "id": "mobile", "width": 390, "height": 844, "dpr": 3, "platform": "mobile" }
    ],
    "captures": [
      { "id": "cap.city.entry", "viewportId": "desktop", "state": "entry", "description": "进入城市的第一个画面" }
    ],
    "metrics": ["nonblank-pixel-ratio", "color-entropy", "edge-density", "luminance-contrast", "fps", "draw-calls", "triangles"],
    "thresholds": {
      "nonblank-pixel-ratio": 0.92,
      "color-entropy": 4.0,
      "edge-density": 0.06,
      "luminance-contrast": 0.35,
      "fps": 50,
      "draw-calls": 120,
      "triangles": 250000
    }
  },
  "approvals": [
    { "gate": "G1-outline", "status": "approved", "approvedBy": "user", "approvedAt": "2026-12-05T08:30:00Z", "version": "1.0.0" }
  ],
  "provenance": {
    "sources": [],
    "generatedBy": "world-design/1.0.0",
    "reviewedBy": ["user"],
    "confidence": "medium",
    "assumptions": ["学习者已掌握向量和坐标系"],
    "changeLog": [
      { "version": "1.0.0", "date": "2026-12-05T09:00:00Z", "summary": "初始契约" }
    ]
  }
}
```

> 注意：上面是**字段示意**，为了控制篇幅，故意省略了重复的岛屿、评估和资产条目，因此不能直接通过 schema 校验。完整、可校验的示例见 `examples/matrix-chapter.json`。

---

## 17. 常见错误

1. **把教材目录当知识点。** “矩阵的定义、矩阵的加法、矩阵的乘法”不是学习路径，是目录。知识点必须带“学习者能做什么”的证据。
2. **所有知识点都 `thresholdConcept: true`。** 阈值概念是少数；全是重点等于没有重点。
3. **先建岛再补地图。** 顺序错了，后面一定返工。地图是骨架，岛是叶子。
4. **世界圣经写成形容词堆砌。** “史诗、震撼、未来感”无法执行；要给色板、材质、尺度、镜头、参考图。
5. **预算写完不校验。** 单岛预算加起来超过全局预算，是整合阶段最常见的爆炸点。
6. **门禁只做“答对才开门”。** 门禁要能诊断、能降难度、能给具体提示，否则学习者会卡死。
7. **故事解释机制。** 故事负责动机，机制负责解释；两者混在一起，会同时损害叙事和准确性。
