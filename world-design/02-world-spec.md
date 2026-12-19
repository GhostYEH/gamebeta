# WorldSpec：单岛输出契约

> 版本：1.0.0  
> 机器校验：`schemas/world-spec.schema.json`  
> 示例：`examples/matrix-island-determinant.json`

## 0. 一句话定义

WorldSpec 是**一个岛屿 worker 的全部输出**。它描述这座岛长什么样、玩家能做什么、每个知识点如何被覆盖、评估如何判定、资产需要哪些、遥测记录什么，以及这座岛如何与前后岛对接。

它不是“设计文档”，而是**可编译、可校验、可局部替换的结构化数据**。整合器只读 WorldSpec，不读自然语言。

---

## 1. 输入边界：worker 只能看到什么

这是保证并发一致性的关键。一个岛屿 worker 的上下文必须被严格限制为：

| 输入 | 是否可见 | 说明 |
|---|---|---|
| `chapterId` | 可见 | 只读 |
| 本章 `worldBible` | 可见 | 美术、叙事、技术约束 |
| 本章 `budgets.perIsland` | 可见 | 单岛预算 |
| 本章 `qaPlan` | 可见 | 必须产出的截图和指标 |
| 自己的 `islandBrief` | 可见 | 任务边界 |
| 自己负责的 `knowledgePoint` | 可见 | 只给本岛相关的点，不给全章 |
| 共享 `assetRegistry` 条目 | 可见 | 只能引用，不能新建同义资产 |
| 其他岛的 `WorldSpec` | **不可见** | 防止互相抄袭/污染 |
| 其他岛的 brief | **不可见** | 只知道自己前后邻居的 `entryState`/`exitState` |
| 章节全文/教材全文 | **不可见** | 由 brief 摘录必要内容 |
| 写权限 | **没有** | 只能提交自己的 WorldSpec |

如果 worker 需要 brief 之外的信息，它必须显式返回 `unresolved`，而不是猜。

---

## 2. 顶层结构

```text
WorldSpec
├─ schemaVersion                 契约版本
├─ islandId / chapterId          绑定
├─ specVersion                   本岛版本
├─ status                        draft / self-checked / submitted / validated / rejected / superseded
├─ meta                          标题、语法、时长、内容哈希、模型、prompt 版本
├─ learning                      知识点、目标、覆盖矩阵、误解处理
├─ narrative                     入口状态、出口状态、节拍、对话
├─ space                         坐标系、边界、地面、氛围、灯光、导航、近中远层
├─ entities                      实体数组
├─ interactions                  交互数组
├─ assessments                   评估数组
├─ assets                        本地资产 + 资产请求
├─ telemetry                     遥测事件
├─ accessibility                 无障碍
├─ performance                   预算估算与实测
├─ qa                            截图、检查、已知风险
└─ provenance                    来源、假设、未解决项、置信度
```

---

## 3. `meta`

| 字段 | 说明 |
|---|---|
| `title` / `subtitle` | 岛名与副标题 |
| `grammar` | 15 种世界语法之一，必须与 brief 一致 |
| `estimatedMinutes` | 1–180，必须与 brief 的量级一致 |
| `contentHash` | `sha256:<64 hex>`，对规范化 JSON 计算，用于缓存和失效 |
| `generatedBy` | 生成器/流程标识 |
| `model` | 模型名 |
| `promptVersion` | prompt 版本 |
| `createdAt` | ISO8601 Z |

`contentHash` 的用途：同一 brief、同一版本、同一模型输出相同内容时，整合器可以复用缓存；内容变了但版本没变时，能检测到漂移。

---

## 4. `learning`：覆盖矩阵

### 4.1 字段

| 字段 | 说明 |
|---|---|
| `knowledgePointIds` | 本岛负责的点，必须等于 brief 的集合 |
| `objectiveIds` | 本岛支撑的目标，必须是 brief 的子集 |
| `coverage[]` | 每个知识点一行：`knowledgePointId`、`entityIds`、`interactionIds`、`assessmentIds` |
| `misconceptionsAddressed[]` | 本岛处理了哪些误解：`id`、`handledBy`（实体/交互/评估 ID） |

### 4.2 覆盖规则

一个知识点要算“被覆盖”，必须同时满足：

1. 至少一个 **实体** 承载它（看得见）。
2. 至少一个 **交互** 让它被操作或验证（动得了）。
3. 至少一个 **评估** 能判断学习者是否掌握（测得出）。

只有实体没有交互 = 3D 课件；只有交互没有评估 = 玩具；只有评估没有实体 = 换皮试卷。

### 4.3 误解处理

每个 `misconception` 必须在 `misconceptionsAddressed` 中出现，并且 `handledBy` 指向至少一个**可触发错误路径**的交互或评估。不要只在 quiz 里提一句“注意不要……”。

---

## 5. `narrative`：故事接力

### 5.1 字段

| 字段 | 说明 |
|---|---|
| `entryState` | 玩家进岛时的状态。必须等于上一岛的 `exitState` |
| `exitState` | 玩家离岛时的状态。必须等于 brief 的 `exitState` |
| `beat` | 本岛主节拍，9 种之一 |
| `beats[]` | 岛内节拍：`id`、`type`、`trigger`、`description` |
| `dialogue[]` | 对话：`id`、`speaker`、`line`、`trigger` |

### 5.2 接力规则

- 第一个岛的 `entryState` 由 `worldBible.narrative.premise` 推导。
- 第 N 个岛的 `entryState` 必须与第 N-1 个岛的 `exitState` **语义一致**。整合器做字符串/关键词校验，人工审核做语义校验。
- 每个岛至少要有一个 `reveal`：玩家离岛时新知道的一件事。没有 reveal 的岛是过场，不是关卡。
- 对话只负责动机、提示、情绪；不得解释机制。机制解释由交互和反馈承担。

---

## 6. `space`：空间

### 6.1 坐标与边界

| 字段 | 说明 |
|---|---|
| `coordinateSystem` | 固定 `three-y-up-right-handed` |
| `origin` | 岛内原点，建议放在入口附近 |
| `bounds.min/max` | 轴的包围盒，必须完全落在 brief 的 `mapSlot` 半径内 |

### 6.2 地面与氛围

| 字段 | 说明 |
|---|---|
| `ground.type` | `terrain`、`grid`、`platform`、`water`、`abstract`、`none` |
| `ground.height` | 地面高度 |
| `ground.materialRole` | 共享材质角色 |
| `ambience.sky` | `gradient`、`hdri`、`solid`、`none` |
| `ambience.fog` | `none`、`linear`、`exponential` |
| `ambience.audioRef` | 环境音资产 ID |
| `ambience.fogColor` / `fogDensity` | 可选 |

### 6.3 灯光

`lightingRig` 必须写清 key、fill、rim、ambient、practicals、shadows。`shadows.castingLights` ≤ 2，`mapSize` ≤ 2048（移动 ≤1024）。

### 6.4 导航

| 字段 | 说明 |
|---|---|
| `navMeshRef` | 导航网格/可行走数据引用 |
| `walkableAreas[]` | 可行走区域 ID |
| `blockedAreas[]` | 禁止区域 ID |
| `maxSlope` | 最大坡度（度） |
| `agentRadius` | 角色半径 |
| `stepHeight` | 可跨越高度 |

硬规则：从 `entrySocket` 到 `exitSocket` 必须存在一条可行走路径；所有 `interactable`、`gate`、`npc` 必须可达。不可达的实体不允许提交。

### 6.5 近中远层

`layers.near/mid/far` 是实体 ID 的分层。近层承担速度感和细节，中层是主要玩法区，远层只做深度暗示。远层实体不得有高面数或高绘制调用。

---

## 7. `entities`：实体

### 7.1 十八种角色

| `role` | 用途 | 是否可交互 | 是否要碰撞 |
|---|---|---|---|
| `hero` | 玩家、主角、核心载具 | 通常否 | 是 |
| `landmark` | 地标、视觉锚点 | 可选 | 是 |
| `interactable` | 可操作装置 | 是 | 是 |
| `hazard` | 危险物 | 可选 | 是 |
| `reward` | 奖励、收集物 | 是 | 否/触发器 |
| `prop` | 装饰、环境细节 | 否 | 可选 |
| `terrain` | 地形、地面 | 否 | 是 |
| `boundary` | 世界边界 | 否 | 是 |
| `portal` | 传送门/路径入口 | 是 | 触发器 |
| `gate` | 门禁 | 是 | 是 |
| `npc` | 引导角色 | 是 | 可选 |
| `signage` | 路牌、说明牌 | 可选 | 否 |
| `spawn-point` | 出生点 | 否 | 否 |
| `collision-proxy` | 碰撞代理 | 否 | 是 |
| `light` | 灯光 | 否 | 否 |
| `vfx-socket` | 特效挂点 | 否 | 否 |
| `ui-anchor` | UI 锚点 | 否 | 否 |
| `ambient-audio` | 环境音源 | 否 | 否 |

规则：

- `light`、`vfx-socket`、`ui-anchor`、`ambient-audio`、`spawn-point`、`signage` 允许 `collision.type = none`；其他角色必须声明碰撞。
- 视觉网格和碰撞代理分离。hero 和 landmark 必须有独立 `collision-proxy` 或明确的 `collision` 形状。
- 每个实体必须有 `accessibility.altText`，即使它只是装饰。

### 7.2 变换

`transform` 包含 `position`、`rotation`（欧拉角，度）、`scale`。所有坐标是岛内局部坐标，整合器按 `mapSlot.position` 平移。

### 7.3 视觉

| 字段 | 说明 |
|---|---|
| `assetRef` | 共享资产 ID 或本地资产 ID |
| `primitive` | `box`、`sphere`、`capsule`、`cylinder`、`cone`、`torus`、`plane`、`extruded`、`lathe`、`tube`、`custom-buffer`、`instanced`、`imported`、`none` |
| `materialRole` | 必须来自 worldBible 的材质角色 |
| `lod[]` | `level`、`distance`、`assetRef` |
| `stateVariants[]` | 状态变体，例如 `idle`、`active`、`broken` |

规则：

- 重复元素（窗户、螺栓、路灯、碎片）必须用 `instanced` 或共享几何。
- 远景必须提供 LOD；没有 LOD 的高面数实体不允许放在 `far` 层。
- 材质角色不得自创；缺角色时向骨架层提 change-request，不得本地新增。

### 7.4 状态机

`states[]` 包含 `id`、`initial`、`transitions[]`（`to`、`trigger`、`animation`）。状态机只描述**玩家可见的状态变化**，不描述内部业务逻辑。

---

## 8. `interactions`：交互

### 8.1 三十种交互原语

| 家族 | `primitive` | 学习者动作 | 典型系统反馈 | 适用 |
|---|---|---|---|---|
| 观察 | `observe` | 注视/点击 | 高亮、信息卡 | 展品、结构 |
| 观察 | `orbit` | 拖拽 | 相机环绕 | 3D 物体 |
| 观察 | `zoom` | 滚轮/双指 | 视野缩放 | 宏观/微观 |
| 观察 | `inspect` | 点击热点 | 局部放大/剖面 | 结构细节 |
| 观察 | `highlight` | 悬停 | 发光/描边 | 找关系 |
| 观察 | `annotate` | 拖标签 | 标签吸附 | 图谱 |
| 比较 | `compare` | 并排/叠加 | 差异高亮 | 概念对照 |
| 比较 | `sort` | 拖拽 | 顺序/分组校验 | 分类 |
| 比较 | `classify` | 拖入分类框 | 归类反馈 | 分类学 |
| 比较 | `match` | 拖拽连线 | 配对反馈 | 术语/映射 |
| 比较 | `order` | 拖拽排序 | 时序校验 | 流程/时间线 |
| 结构 | `assemble` | 拖零件 | 吸附/成形 | 组装 |
| 结构 | `disassemble` | 点击/拖拽 | 零件分离 | 拆解 |
| 结构 | `connect` | 拖线 | 连接/拒绝 | 因果/电路 |
| 流程 | `route` | 拖路径 | 数据流动画 | 数据通路 |
| 流程 | `trace` | 沿路径移动 | 路径高亮 | 流程追踪 |
| 流程 | `step-through` | 下一步 | 状态推进 | 算法/协议 |
| 流程 | `run` | 按钮 | 动画/结果 | 算法执行 |
| 流程 | `code-edit-run` | 编辑代码 | 输出/报错 | 编程 |
| 参数 | `set-parameter` | 滑块/输入 | 实时响应 | 模拟 |
| 参数 | `predict` | 选择/输入 | 揭晓对比 | 科学推理 |
| 参数 | `measure` | 拖动量具 | 读数 | 测量 |
| 任务 | `quiz-gate` | 选项/输入 | 开门/提示 | 门禁 |
| 任务 | `dialogue-choice` | 选项 | 分支 | 叙事/伦理 |
| 任务 | `collect` | 靠近/点击 | 入包/图鉴 | 记忆 |
| 任务 | `build` | 放置 | 结构成形 | 创造 |
| 任务 | `repair` | 选工具/工序 | 状态恢复 | 职业 |
| 反思 | `teach-back` | 语音/文本 | 评分/追问 | 费曼 |
| 反思 | `reflect` | 文本/选择 | 记录/提示 | 元认知 |
| 探索 | `navigate` | WASD/点击 | 移动 | 世界探索 |

**多样性规则**：同一座岛内，连续两个交互不得使用同一原语；整章内，同一原语不应超过所有交互的 30%。这条规则直接对应“相邻 interactive 不能同 widgetType”的教学法原则。

### 8.2 交互字段

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 唯一 |
| `primitive` | 是 | 30 种之一 |
| `targetEntityIds` | 是 | 至少一个，必须存在 |
| `conceptRefs` | 是 | 至少一个知识点 |
| `learnerAction` | 是 | `verb`、`input`、`constraints` |
| `systemResponse` | 是 | `immediate`、`onSuccess`、`onFailure`、`onIdle` |
| `stateChanges[]` | 是 | `target`、`from`、`to` |
| `assessmentRef` | 否 | 绑定评估 |
| `narrativeCue` | 否 | 叙事提示 |
| `difficulty` | 是 | 1–5 |
| `hints[]` | 是 | 至少一条：`level`、`text`、`afterSeconds` |
| `reducedMotionFallback` | 是 | 减少动态时的替代反馈 |
| `telemetryEvents[]` | 是 | 引用遥测事件 ID |

### 8.3 四段反馈

每个交互必须写清四个时刻：

1. `immediate`：玩家一动手，立刻发生什么（高亮、声音、吸附）。
2. `onSuccess`：正确完成后发生什么（开门、成形、得分、故事推进）。
3. `onFailure`：错误时发生什么（可视化后果、诊断提示，而不是“答错了”）。
4. `onIdle`：玩家卡住时发生什么（提示、NPC 引导、环境变化）。

没有 `onFailure` 的交互是假交互；没有 `onIdle` 的交互会把学习者困住。

### 8.4 提示

提示必须分层：

- 第 1 层：方向性提示（“看看面积和边长的关系”）。
- 第 2 层：具体提示（“先量一下底边”）。
- 第 3 层：接近答案（“行列式绝对值等于面积倍率”）。
- 第 4 层：直接演示或跳过。

`afterSeconds` 控制出现时机；不要一上来就给答案。

---

## 9. `assessments`：评估

### 9.1 十种类型

| `type` | 用途 | 是否可为门禁 |
|---|---|---|
| `diagnostic` | 学前诊断，找先备缺口 | 否 |
| `formative-inline` | 交互过程中的即时判断 | 否 |
| `gate-check` | 通过才能继续 | 是 |
| `quiz` | 集中测验 | 可选 |
| `performance-task` | 实际完成一个操作任务 | 是 |
| `transfer-task` | 新情境迁移 | 是 |
| `teach-back` | 让学习者讲给 NPC/系统听 | 可选 |
| `project` | 综合项目 | 可选 |
| `reflection` | 反思记录 | 否 |
| `self-assessment` | 自评 | 否 |

### 9.2 题目类型

`single-choice`、`multi-choice`、`true-false`、`short-answer`、`numeric`、`ordering`、`matching`。

### 9.3 评分与反馈

| 字段 | 说明 |
|---|---|
| `id` | 本岛评估 ID，例如 `matrix.as.gate-determinant` |
| `blueprintId` | 对应 ChapterSpec `pedagogy.assessmentPlan` 中的蓝图 ID，整合器据此核对类型、门禁和权重 |
| `successCriteria[]` | 可观察的通过标准，不写“理解了” |
| `rubric[]` | 四级量规：novice、developing、proficient、exemplary |
| `passThreshold` | 0–1，门禁必须写 |
| `feedback.correct` | 正确后的解释，要说明“为什么对” |
| `feedback.incorrect` | 错误后的诊断，要指出“错在哪一步” |
| `feedback.hint` | 下一次尝试前的提示 |
| `attempts.max` | 1–20 |
| `attempts.scoring` | `best`、`last`、`average` |

门禁规则：

- 失败不能只返回“再试一次”；必须返回诊断和降难度路径。
- `mastery` 门禁允许多次尝试，但每次尝试应变化题目或情境，不能原题重复。
- 评估必须绑定 `conceptRefs`，否则无法进入覆盖矩阵。
- `blueprintId` 必须存在于 ChapterSpec 的 `assessmentPlan`；`type` 和 `gate` 必须与蓝图一致。整合器用它证明“章节要求的评估确实在岛里发生了”，而不是岛 worker 自己发明了一套考试。

---

## 10. `assets`：本地资产与请求

### 10.1 本地资产

`local[]`：`id`、`type`、`path`。只允许引用已存在、可解析的文件。

### 10.2 资产请求

`requests[]`：`id`、`type`、`description`、`priority`、`reuseKey`、`budgetKB`、`variants[]`。

规则：

- worker 只能请求，不能直接调用生成 API。
- 请求必须带 `reuseKey`，中央资产库先查重再生成。
- `priority: critical` 的请求失败会阻塞该岛；其他优先级可降级。
- 所有请求必须说明“用来做什么”，不能只写“一个好看的石头”。

---

## 11. `telemetry`：遥测

### 11.1 十八种事件

| 家族 | 事件 |
|---|---|
| 进入/离开 | `enter-island`、`exit-island`、`session-end` |
| 接近/观察 | `approach-entity`、`inspect`、`path-deviation` |
| 交互 | `interact-start`、`interact-success`、`interact-failure`、`hint-request`、`idle-timeout` |
| 门禁/评估 | `gate-pass`、`gate-fail`、`quiz-answer`、`quiz-retry` |
| 反思/迁移 | `teach-back`、`reflection-submit`、`collect` |

### 11.2 七种学习信号

`engagement`、`confusion`、`mastery`、`misconception`、`pacing`、`dropout-risk`、`transfer-readiness`。

每个事件必须声明：

- `payloadSchema`：允许的字段及类型，避免遥测变成垃圾袋。
- `learningSignal`：这个事件用来推断什么。
- `sampling`：`every`、`session`、`sampled`。

隐私规则：不收集姓名、设备 ID、精确位置；只收集学习行为。需要身份时用匿名学习者 ID。

---

## 12. `accessibility`：无障碍

| 字段 | 要求 |
|---|---|
| `reducedMotion` | 必须为 true，提供减少动态的替代反馈 |
| `colorBlindSafe` | 必须为 true；不能只靠颜色区分危险/奖励 |
| `keyboardNav` | 桌面必须支持 |
| `screenReader` | 关键信息必须有文本替代 |
| `textAlternatives` | 所有音频/语音提示必须有文字 |
| `contrastRatio` | ≥ 4.5 |
| `captions` | 有语音时必须为 true |
| `touchTargetMinPx` | ≥ 44 |

---

## 13. `performance`

| 字段 | 说明 |
|---|---|
| `estimated.drawCalls/triangles/textures/materials` | 提交前必须估算 |
| `measured.fps/drawCalls/triangles/textureMemoryMB` | 跑过浏览器后填写 |
| `optimizations[]` | 做了哪些优化：instancing、LOD、合并材质、贴图图集 |
| `budgetStatus` | `within`、`over-with-waiver`、`over-blocking` |

规则：`estimated` 的每一项都必须 ≤ brief 的 `budget` 对应项；`over-blocking` 不允许提交。

---

## 14. `qa`

### 14.1 截图

`captures[]`：`id`、`viewportId`、`state`、`path`、`description`。

必须覆盖：`entry`、`idle`、`inspect`、`interaction-start`、`interaction-success`、`interaction-failure`、`gate-open`、`gate-closed`、`exit`、`reduced-motion`。至少一个 `mobile` 视口。

### 14.2 检查

`checks[]`：`id`、`type`、`status`、`message`、`evidence[]`。

检查类型 15 种：`schema`、`id-uniqueness`、`reference-integrity`、`knowledge-coverage`、`objective-alignment`、`assessment-alignment`、`connectivity`、`narrative-continuity`、`style-consistency`、`budget`、`performance`、`accessibility`、`runtime-smoke`、`visual-regression`、`pedagogical-review`。

### 14.3 已知风险

`knownRisks[]`：明确写出“这座岛目前还弱在哪”。不允许用“无”敷衍；没有风险通常意味着没检查。

---

## 15. 十五条硬性不变量

1. `islandId` 和 `chapterId` 与 brief 一致。
2. 所有实体、交互、评估、遥测 ID 在本岛内唯一，且符合点分格式。
3. 每个 `interaction.targetEntityIds` 都能解析到实体。
4. 每个 `assessmentRef` 都能解析到本岛评估，且评估的 `blueprintId` 能解析到章节评估蓝图。
5. 每个实体的 `conceptRefs` 都是 `learning.knowledgePointIds` 的子集。
6. 每个知识点在 `coverage` 中至少有 1 个实体、1 个交互、1 个评估。
7. `narrative.entryState` 与上一岛 `exitState` 语义一致；`exitState` 与 brief 一致。
8. 导航图从 `entrySocket` 到 `exitSocket` 连通；所有 `interactable`/`gate`/`npc` 可达。
9. 每个门禁评估都有 `passThreshold` 和 `feedback.incorrect`。
10. 每个交互都有 `reducedMotionFallback` 和至少一条 `hint`。
11. 除 `light`、`vfx-socket`、`ui-anchor`、`ambient-audio`、`spawn-point`、`signage` 外，每个实体都有碰撞。
12. 每个预算项 ≤ brief 的对应预算。
13. QA 截图覆盖全部必需状态，且至少有一个移动视口。
14. `contrastRatio ≥ 4.5`，`touchTargetMinPx ≥ 44`；例外必须写进 `knownRisks`。
15. 运行时不包含密钥、外部 API 调用、远程私有 URL；所有资产本地可解析。

---

## 16. 状态与交接

| `status` | 含义 | 谁可以推进 |
|---|---|---|
| `draft` | worker 正在写，允许暂缺内容；提交前必须补齐并通过 schema | worker |
| `self-checked` | schema、引用、覆盖矩阵通过 | worker |
| `submitted` | 截图和预算检查通过，交给整合器 | worker |
| `validated` | 整合、风格、教学审核通过 | 整合器/人工 |
| `rejected` | 需要重做，必须附失败码 | 整合器/人工 |
| `superseded` | 被新版本替代 | 调度器 |

`rejected` 的失败码与修复建议写回 TaskGraph 对应节点的 `failure`，不塞进 WorldSpec；WorldSpec 只保留 `status` 和 `provenance.unresolved`。不能只写“重做”。

---

## 17. 反模式清单

以下任何一条出现，WorldSpec 直接打回：

1. **八个岛同一种交互。** 每岛都是“点一下、弹窗、答题”，没有空间行为。
2. **有实体，没交互。** 3D 课件，不是世界。
3. **有交互，没评估。** 玩具，无法证明学习发生。
4. **有评估，没实体。** 换皮试卷。
5. **入口/出口 socket 缺失。** 整合器无法拼接。
6. **`Math.random()` 驱动 VFX。** 破坏可复现性和视觉回归。
7. **每帧 new Vector3/BufferGeometry/Material。** 内存抖动和 GC 卡顿。
8. **深度硬切。** 烟、护盾、光束与地面/角色硬相交，没有深度软粒子。
9. **发光圆环代替建模。** 用 bloom 掩盖简陋几何。
10. **唯一全尺寸贴图做小贴花。** 纹理内存爆炸。
11. **UI 挡住下一个决策。** 玩家看不到威胁/奖励/路线。
12. **只靠颜色区分危险与奖励。** 色盲不可用。
13. **故事台词解释公式。** 叙事和机制互相打架。
14. **`knownRisks` 写“无”。** 通常意味着没做检查。
15. **预算估算缺失。** 提交时才发现超预算，返工成本最高。

---

## 18. 最小示例

完整可校验示例见 `examples/matrix-island-determinant.json`。它演示了：

- 一个“行列式广场”岛，包含面积网格、缩放装置、逆矩阵开关、秩悬崖、零空间深井、NPC 引导。
- 8 个交互：`measure`、`set-parameter`、`predict`、`connect`、`compare`、`route`、`quiz-gate`、`teach-back`。
- 4 个评估：`gate-check`、`performance-task`、`transfer-task`、`reflection`。
- 完整的覆盖矩阵、遥测事件、无障碍、预算和 QA 截图。

建议先读示例，再回头看本文字段表；字段的用法在示例里更直观。
