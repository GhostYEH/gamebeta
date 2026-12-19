# World Design Studio（MVP）

> **2026-12-06 清理**：Three.js 播放器（`game-vite/`、`public/game/`、`public/game-v2/`、`public/game-shots/`）已移除。
> 当前可玩运行时为 `../godot-client`；本文件中关于浏览器播放器、试玩 URL、Three.js 预览渲染的说明仅作历史参考。
> 课程生成后端（`server.js`、`lib/`、`data/`）保留可用。

可玩课程入口为 `/ai-course.html`。可直接输入主题，上传课程资料时可省略主题。默认的混合模式先尝试模型，遇到网关故障时会如实显示状态。单摆短课有本地课程材料，可使用规则模式运行。

生成会先把课程材料编成首节课，包含 NPC 讲解、例题、理解检查、现场实践及回顾。符合已接入模型的主题使用对照测量，其他课程使用基于材料的案例分类。模型提供课程内容，运行时负责计算观测值和评估玩家的提交。

生成结果通过同源的 `/play/index.html?world=<worldId>` 进入 Godot。播放器在启动时从 `/api/worlds/<worldId>/bundle` 获取已发布世界。更新课程包无需重新导出播放器。

输入任意学习主题，生成教学规划和可选的课程世界。选定世界后，可生成单岛活动任务书，或把支持的玩法编译成浏览器关卡。

- 前端使用原生 HTML、CSS 和 JavaScript，2.5D 关卡使用本地 Three.js 固定等距镜头。
- 2.5D 顺序关卡由 Vite 构建的 Three.js 播放器运行，默认固定俯角约 54°，不支持自由旋转；`?view=3d` 可回退到旧的第三人称视角。B+ 树点查关卡使用二维界面和可独立验证的分支规则。
- 后端：Node.js 原生 `http`，零运行时依赖
- 模型与上游：以 `.env` 的 `LLM_MODEL`、`LLM_BASE_URL` 为准
- 密钥：只存在于服务端 `.env`，浏览器不会接触

---

## 启动

```bash
cd G:\组件测试\world-design-app
node server.js
```

打开 `http://127.0.0.1:8787`。

开发时可用自动重启：

```bash
node --watch server.js
```

如果 `8787` 被占用，修改 `.env` 里的 `PORT`。

修改 2.5D 播放器源码后，在 `game-vite` 目录运行 `npm run build`。构建产物直接服务于 `/game/`，已入库素材和生成的关卡规格保留在部署目录。

---

## 目录

```text
world-design-app/
├─ server.js              HTTP 服务、路由、静态文件、错误处理
├─ lib/
│  ├─ config.js           .env 读取与公开配置
│  ├─ llm.js              OpenAI 兼容客户端 + JSON 修复
│  ├─ prompts.js          大纲 / 单岛 / 关卡选择 / Learning Design / Game Design 提示词
│  ├─ schemas.js          outline / world / game-spec / Learning Plan V2 的 JSON Schema
│  ├─ normalize.js        outline / world 的模型输出归一化
│  ├─ learning-design.js  Learning Design 编译、审计与生成
│  ├─ game-design.js      Game Design 编译、审计、生成与机器可读交互合同
│  └─ game-spec.js        严格 game-spec 编译器（选节点 → 可玩合同）
├─ content/
│  ├─ game-spec.schema.json
│  ├─ learning-design.schema.json
│  ├─ game-design.schema.json
│  └─ island.control.game-spec.json
├─ crates/world-core/     Rust no_std 路线状态机 → WASM
├─ public/
│  ├─ index.html
│  ├─ styles.css
│  ├─ app.js
│  └─ game/               Three.js 2.5D 关卡运行时、spec、WASM
├─ scripts/
│  ├─ check-outline.mjs   大纲结构 / 教学语义检查器
│  ├─ check-game-spec.mjs game-spec 合同检查器
│  ├─ check-world.mjs     world 合同检查器
│  ├─ test-game-design-unit.mjs  Game Design 编译 / 审计单测
│  ├─ test-game-design.mjs       六学科 Game Design 真实生成
│  └─ test-content-generation.mjs 多课程内容生成实测
├─ data/                  最近一次成功结果与测试产物
├─ .env                   本地密钥（已被 .gitignore 忽略）
└─ package.json
```

---

## API

工作台先生成教学规划，随后对照可用素材生成世界候选。选定方案后，才根据其中的学习目标、评估蓝图和布局模板生成单岛。

| 请求 | 输入 | 返回 |
| --- | --- | --- |
| `POST /api/learning-plan` | `course`、`audience`、`duration`、`language`，可附 `learningGoals` 字符串数组、`background` 和 `sourceText` | `input`、`plan`、教学方法与所选活动类型 |
| `POST /api/world-plans` | 上一步的 `{ input, plan }` | `candidates`，包含地图、素材引用、布局模板和待补资源 |
| `POST /api/select-world-plan` | `{ input, plan, candidates, index }`，从零开始编号 | 已保存的 `outline`，包含教学规划、岛屿和评估蓝图 |
| `POST /api/world` | `{ outline, islandId }` | 单岛草案、评估覆盖、界面布局和是否可编译 |
| `POST /api/game-spec` | `{ outline, islandId, world, goalId? }`。同岛有多个可玩目标时，`goalId` 指定本次关卡目标 | 通过校验的关卡和试玩 URL |
| `POST /api/lesson-plan/markdown` | `{ plan, methodNames?, formats? }` | 可直接下载的 Markdown 教案 |

旧脚本可继续调用 `POST /api/outline` 并使用旧版存档。运行 `npm run test:lesson` 可用本地模型桩验证生成链。

### Learning Design（教学设计合同）

`POST /api/learning-design` 面向任意学科主题或教师材料，生成 `LearningDesign` JSON 与一份可直接进入原有世界/关卡流水线的 Learning Plan V2。

| 请求 | 输入 | 返回 |
| --- | --- | --- |
| `POST /api/learning-design` | `course` 或 `topic`（2–500 字）、`audience`、`duration`、`language`，可附 `sourceText`、`background`、`learningGoals`、`subject`、`difficulty` | `design`、`plan`、`quality`、`summary` |
| `POST /api/learning-design/from-plan` | `{ plan, input? }`，把已有 Learning Plan V2 投影成 LearningDesign，不调用模型 | `design`、`quality` |
| `POST /api/learning-design/validate` | `{ design, plan?, input? }` | 结构校验 + 教学质量审计结果 |
| `GET /api/learning-design/schema` | 无 | `designSchema`、`planSchema` |

数据归属只有一份：知识点、目标、误解正文、课时节拍仍由 Learning Plan V2 拥有；LearningDesign 只补齐认知层级、关键概念、公式/规则、语义关系、误解成因和考核类型，并通过 `kp.*`、`goal.N`、`ab.goal.N` 引用同一批实体，不复制第二套 ID。

质量审计覆盖：先修关系有环/逆序、知识点重复、知识点图不连通、模糊学习目标、误解成因模板化、考核与目标错配、公式学科适配、跨学科污染（按方法词判定，主题词借用只警告）、材料引文回查、难度与目标学习者匹配。`quality.status` 为 `pass` / `review` / `fail`，`errors` 会阻断生成，`warnings` 进入人工复核。

```bash
npm run export:design-schema   # 导出 content/learning-design.schema.json
npm run test:design            # 12 个校验器单测（不调用模型）
npm run test:design:live       # 五学科真实生成 + 样例 + 测试报告
```

### Game Design（游戏设计合同）

`POST /api/game-design` 消费一份已完成的 `LearningDesign`，把目标、知识点、误解和考核编排成带真实玩法、关卡、语义对象、奖励和机器可读交互合同的 `GameDesignSpec`。它不重新生成教学目标，也不复制知识点；所有引用继续使用 `goal.N`、`kp.*`、`ab.goal.N`。

| 请求 | 输入 | 返回 |
| --- | --- | --- |
| `POST /api/game-design` | `{ design }`，可附 `plan`、`themeHint`、`modeHints`、`maxTasksPerLevel`、`maxAttempts` | `design`、`quality`、`summary` |
| `POST /api/game-design/compile` | `{ design, draft }`，把已有玩法草稿确定性编译，不调用模型 | `design`、`quality`、`summary` |
| `POST /api/game-design/validate` | `{ design, learningDesign?, plan? }` | Schema 校验 + 教学引用/玩法/执行状态审计 |
| `GET /api/game-design/schema` | 无 | `designSchema`、`draftSchema` |

产品边界：Game Design 只定义“学生玩什么、做什么、交什么证据”，对象只写 `semanticRole`、`assetCategory`、`requiredState`、`unlockCondition` 等语义字段，不写坐标、模型或 Three.js。Scene Design 负责把对象放进 2.5D 场景；Interaction Engine 负责按 `interactionType`、`inputSchema`、`validationRef` 执行。每个任务的 `execution.status` 必须与 `activity-spec.js` 的 Validator Registry 一致：`available` 才能标 `playable`，未实现只能标 `planned`，没有校验器标 `unsupported`。

```bash
npm run export:game-design-schema   # 导出 content/game-design.schema.json
npm run test:game-design            # 12 个编译/审计单测（不调用模型）
npm run test:game-design:live       # 矩阵、物理、化学、历史、编程、语言六学科真实生成
```

### 教学规划的下游交接字段

`POST /api/learning-plan` 默认输出 `planVersion: 2`。它不是只给教师看的摘要：每个新增字段都对应后续一段实际消费。

| 教案字段 | 下游用途 |
| --- | --- |
| `knowledgePoints[].content.coreClaim / workedExample / boundaryCase` | `/api/world` 的本岛知识点上下文，决定实体、示范例和边界检查 |
| `goals[].misconceptions` | `/api/world` 的 `teaching.misconception`，以及 `/api/game-spec` 的失败反馈 |
| `goals[].worldAffordance` | `/api/world-plans` 选岛语法；`/api/world` 安排可操作实体、可见变化和不变量 |
| `goals[].evidenceRubric` | 编译进 `outline.assessments[].criteria`，再进入 `world.assessments.successCriteria` 和 `gameSpec.assessment.successCriteria` |
| `goals[].hintLadder` | `/api/game-spec` 的 `coreLoop.instruction` 第 1 级提示 |
| `goals[].failureModes` | `/api/game-spec` 的 `coreLoop.failure` / `retry` |
| `lessonFlow` | 教师课时脚本；`/api/world` 的本岛节拍、产出和检查点 |

旧版 plan 仍可读；模型回退到旧结构时会在 `warnings` 标注，工作台也会显示提示。

服务端会对教案做深度校验：主调用若漏掉 `lessonFlow`，只单独补这一组字段并重新校验，不重跑整份教案。

CPU 的 ADD/SUB 数据通路可生成指令调试台。四件模型分别绑定取指、读寄存器、ALU 运算和写回。模拟器计算实际结果，验证目的寄存器，在出错时保留已通过的步骤。工作台顶部可打开素材库和固定示范。运行 `npm run test:cpu` 校验指令训练规则。

### 玩法规则与生成交接

规则库登记了 17 种机制和活动，每项包含适用目标、初始条件、学生操作、掌握证据、错误恢复和变式。教学规划从目录匹配目标，世界候选和单岛收到对应机制的详细规则，编译器接收已选目标的评估和可运行机制。工作台会标出活动能否试玩。完整规则见 [gameplay-rules.js](./lib/gameplay-rules.js)。

| 学习任务 | 可用规则 |
| --- | --- |
| 跟随流程或根据键值定位 | 空间路线、B+ 树分支点查，均可编译为浏览器关卡 |
| 检查流程或修复结构 | 步骤编排、分类与反例、搭建与验证、故障诊断 |
| 预测结果或比较条件 | 调参与预测、对照辨析、预测与解释、对照实验 |
| 从材料支持结论或作情境决策 | 证据调查、情境抉择、引导讨论 |
| 解释、练习或产出作品 | 复述与反例、约束型项目、辨析测验、分步练习 |

课堂活动在单岛任务书中给出实施条件、操作、评估和重试。新版空间路线为每个节点绑定一条可见线索。结算展示运行时能验证的操作结果，教师使用任务书中的解释和迁移要求做进一步评价。

### `GET /api/health`

返回服务状态、模型名、上游地址、是否已配置密钥。不会返回密钥本身。

### `GET /api/latest`

返回最近一次保存的 `outline`、对应的 `world`，以及已生成的 `gameSpec` 和 `playUrl`。刷新可恢复上一次结果。

### `GET /api/assets`

返回本地素材目录。世界规划和界面设计收到的是经主题或已选方案筛过的素材 ID、名称、类型、标签和用途。运行时按校验后的 ID 从目录取得路径和许可。素材文件位于 `public/game/assets/`，来源见该目录下的 `CREDITS.md`。

素材目录当前覆盖 15 种课程场景语法（grammar），每种语法各有一套 7–9 件 kit 资源，标签为 `kit.<grammar>`：

| grammar | kit | 主要用途 |
| --- | --- | --- |
| `workshop` | 工坊产线 | 工序、节拍、部件操作 |
| `laboratory` | 实验台 | 比较、变量、验证 |
| `archive` | 档案馆 | 资料、证据、出处 |
| `district` | 街区 | 区域、路线、空间叙事 |
| `museum` | 博物馆 | 展项、导览、概念对比 |
| `studio` | 演播工位 | 创作、录制、作品展示 |
| `training-ground` | 训练场 | 分级练习、时机、巩固 |
| `job-site` | 施工现场 | 职业工序、安全边界、进度 |
| `debate-hall` | 议事厅 | 立场、证据、表决 |
| `observatory` | 天文台 | 观测、记录、假设验证 |
| `memory-palace` | 记忆宫殿 | 空间记忆、复述、提取 |
| `spiral-tower` | 螺旋塔 | 逐层递进、累积复习 |
| `bazaar` | 集市 | 交易、分类、资源交换 |
| `theater` | 剧场 | 角色、情境、分幕叙事 |
| `archipelago` | 群岛 | 航线、区域关系、探索 |

新增 kit 的模型来自 Kenney 的 CC0 资源包，原始压缩包保存在项目根目录 `资源包/`。重建某一批 kit 的模型、预览图和总览图：

```bash
python3 scripts/build-asset-kits.py          # 按脚本内的 KITS 定义抽取 GLB/共享贴图
node scripts/render-model-previews.mjs       # 用 Three.js 渲染每件模型的 640×460 预览图
node scripts/render-kit-covers.mjs           # 用 Three.js 渲染每套 kit 的 1280×720 总览图
```

修改 `KITS` 后先运行 `python3 scripts/build-asset-kits.py --check` 校验模型名，再执行构建。新条目需要合并进 `content/asset-catalog.json`；构建脚本会输出 `content/asset-kits.generated.json`，合并时保留已有条目。

### `POST /api/outline`

请求：

```json
{
  "course": "我想了解 CPU 的内部构成，这涉及计算机组成原理",
  "audience": "undergraduate",
  "duration": 90,
  "language": "zh-CN"
}
```

返回 `outline`：标题、核心理解、知识点、岛屿、路径、幕、评估、风险提示。

### `POST /api/world`

请求：

```json
{
  "course": "计算机组成原理",
  "islandId": "island.alu",
  "outline": { "...": "上一接口返回的 outline" },
  "language": "zh-CN"
}
```

返回 `world`：故事接力、美术方向、实体、交互、评估、QA 风险。

### `POST /api/game-spec`

玩法设计根据学习目标和评估蓝图提出路线或分支练习，本地编译器校验后交给界面设计。界面设计生成主操作文案、反馈位置、素材 ID 和可复制的前端简报。工作台显示各阶段产物，播放器应用支持的布局与素材配置。默认复用 `LLM_MODEL`，也可以用 `LLM_UI_MODEL` 在同一上游单独指定界面模型。

请求：

```json
{
  "course": "计算机组成原理",
  "islandId": "island.control",
  "outline": { "...": "上一接口返回的 outline" },
  "world": { "...": "上一接口返回的 world" },
  "language": "zh-CN"
}
```

返回 `gameSpec`、`playUrl` 与模型用量。生成结果会写入：

```text
data/game-spec-latest.json
public/game/specs/generated.<islandId>.<fingerprint>.json
```

路线必须引用已有交互实体和评估。分支练习校验叶页区间、分隔键和目标键。规格错误返回 422 并保留上一次有效结果。独立界面设计失败时，关卡使用已选世界布局和本地默认反馈，工作台显示回退状态。

---

## 关键实现

### 1. 密钥不下发

前端只请求本机后端。后端从 `.env` 读取 `LLM_API_KEY`，再向 `LLM_BASE_URL` 发请求。静态文件只从 `public/` 提供，`.env` 不可访问。

### 2. JSON 约束与兜底

提示词不是把模型当“课程设计师”，而是当“JSON 编译器”：给出完整 JSON 模板，要求只填值、不改键。后端同时请求 `response_format: json_schema`；如果上游不认这个字段，会自动降级到 `json_object`，再降级到无 `response_format`。

即使这样，后端仍然会：

1. 去掉 Markdown 代码围栏；
2. 截取第一个 `{` 到最后一个 `}`；
3. 解析失败时，把原文发回模型做一次“只修 JSON、不改事实”的修复；
4. 再失败才返回 `invalid_json`。

`hy4flash` 是推理模型，单次生成通常需要 40–70 秒；`.env` 里的 `LLM_MAX_TOKENS=32000` 同时覆盖推理和正文。若经常截断，可调到 `64000`。

### 3. 结构归一化

`lib/normalize.js` 会补齐模型漏掉的字段、修正非法枚举、去重 ID、过滤不存在的引用、给缺失坐标的岛屿排网格、补最少一条路径，并把知识点限制在 10 个、岛屿限制在 4 座。前端因此不会因为模型少一个字段而崩。

### 4. 单岛生成

整章大纲先冻结；`/api/world` 只接收一座岛和它负责的知识点，不让模型重新决定岛屿数量或拓扑。这对应设计文档里的“并行叶子，串行骨架”。

---

## 测试

健康检查：

```bash
curl http://127.0.0.1:8787/api/health
```

如果返回 `hasApiKey: true`，说明 `.env` 已读到密钥。若模型服务未启动，生成接口会返回 `connection_failed`，前端会显示错误。

最近一次成功结果会写入：

```text
data/outline-latest.json
data/world-latest.json
```

### 大纲检查

生成大纲后运行：

```bash
npm run check
```

检查器会验证 ID 唯一性、知识点归属、前置 DAG、岛屿数量与位置、路径端点与连通性、幕覆盖、评估覆盖、gate 数量，以及 grammar 与知识类型是否匹配。结构错误会返回非零退出码；教学语义问题以 warning 列出，仍需人工判断。

### game-spec 合同检查

```bash
npm run check:game
```

检查节点数量、`correctOrder` 与 `nodes` 一致性、实体引用、位置/颜色合法性、调色板、评估类型，以及 `rustCore.entry` 对应的 WASM 是否真实存在。

### 多课程内容实测

```bash
npm run test:content
```

对 5 门不同课程（CPU、光合作用、工业革命、红楼梦、B+ 树）依次生成单岛草案和可玩关卡，结果写入 `data/test-worlds/`、`data/test-game-specs/` 与 `data/content-test-summary.json`。这个脚本只负责调用与记录，不会替模型补内容；失败会保留错误信息。

---

## 2.5D 视角

- 默认使用固定等距镜头：桌面约 54° 俯角，窄视场（FOV 32），只跟随玩家平移，不旋转。
- `?view=3d` 保留旧的第三人称镜头，便于对比。
- `document.body.dataset.view` 会标记 `2.5d` 或 `3d`，方便自动化测试。
- 2.5D 不再追求自由 3D 探索；场景按“舞台 + 站台 + 路线”组织，优先保证俯视可读性。

## 当前边界

- 当前 `mechanic` 只实现了 `route`（单线顺序）；还没有物理、战斗、经济或自由移动。
- 生成结果是可试玩的知识点小游戏，不是最终教材；事实与教学法仍需要人工审核。
- 模型输出可能有事实错误，前端会展示 `warnings` / `qaRisks`，不要直接当作教材。
- 2.5D 运行时是程序化低多边形：固定等距镜头、发光节点、HUD、键盘/鼠标输入；建筑与道具可用 GLB 或贴图 sprite，角色仍是程序化几何。

## 世界视觉与 5 门回归

`public/game/world-visuals.js` 负责把 game-spec 的 `grammar`、`biome`、`palette`、`materials` 和未入路线实体落地成场景：

- 按 grammar 生成舞台桁架、工厂管道、院落围墙、实验室穹顶、档案书架、螺旋塔等。
- 按 biome 补工业、历史、自然、抽象、空间、水下、城市、室内氛围。
- 同属 `workshop/industrial` 的课程会按场景文本分成钢架化工、纺织车间、键架工坊三种布景，避免只换颜色。
- 未入路线的实体以 ambient 形式出现，名称写入 `document.body.dataset.ambientLabels`。

最近一轮 5 门课程（CPU、高中生物、高中历史、高中语文、大学数据库）全部手动点击走通，错误数 0；8 个 game-spec 全部通过合同检查。审计结论、剩余限制和截图见 `G:\组件测试\世界生成核查报告.md`。

```powershell
npm run check:world
npm run check:game
```

---

## Scene Design（Agent C）

Scene Design 把 Agent A 的 `LearningDesign` 与 Agent B 的 `GameDesignSpec` 编译成独立的 `SceneDesignSpec`，再通过 `scene.composition` 交给原有 Game-spec Compiler 和 2.5D Runtime。它不复制教学目标、知识点或任务正文，只保留 `goal.N`、`kp.*`、`obj.*`、`task.N` 等引用。

### 核心文件

- `lib/asset-semantics.js`：从 `content/asset-catalog.json` 派生资产语义，按 `kit.<grammar>` 判断 Grammar 兼容性。
- `lib/scene-layout.js`：15 个 Grammar 的节点布局、focal 框、可见边界、UI 安全区、blockout 与投影遮挡检查。
- `lib/scene-design.js`：`SceneDesignSpec` 编译、审计、校验、LLM 生成和确定性 fallback。
- `lib/prompts.js`：`sceneDesignPrompt()`，只让模型输出 focal/props/assetChoices/layoutNotes，不输出坐标、尺寸或 Three.js。
- `content/scene-design.schema.json`、`content/scene-design-draft.schema.json`：导出 Schema。

### 结构

`SceneDesignSpec` 包含：

- Game Setting 引用：`learningDesignRef`、`gameDesignRef`、`basicInformation`、`grammar`、`biome`、`kit`。
- 教学 focal：`focal.kind`、`data`、`gameObjectId`、`conceptId`、`objectiveId`、`interactionId`、`renderer`、`sceneEntityId`、`position`、`size`。
- 五类实体：`educational`、`interactive`、`feedback`、`environment`、`decoration`。
- 教学支持：`props` 只允许规则、当前任务、常见错误，最多 3 个。
- 布局与灰盒：`layout`、`blockout`（focalBox、entity footprint、route、camera、UI safe area、checks）。
- 任务绑定：`taskBindings`，每个 Game Design task 都有 focal、主对象、反馈对象、场景对象和 `executionStatus`。
- 资产选择：`assets`、`kit`；缺少 Kit 时保留程序化几何体，不跨 Grammar 混用资产。
- 诚实状态：`quality.status` 为 `pass` / `review` / `fail`；不能执行的任务保留 `planned` 或 `unsupported`，不伪造 playable。

### 模式与机制

Scene Design 不硬编码“三个门、三个节点、三个选择题”。`inferGrammar()`、`focalKind()`、`buildEntitySkeletons()` 和 `taskBindings` 由学科、目标、知识点、误解、GameDesign 机制和对象语义共同决定。六个测试学科分别生成：

| 学科 | Grammar | Biome | Focal |
| --- | --- | --- | --- |
| 数学/矩阵 | workshop | industrial | matrix-board |
| 物理 | laboratory | industrial | apparatus |
| 化学 | laboratory | industrial | apparatus |
| 历史 | archive | historical | diagram-board |
| 编程 | studio | interior | diagram-board |
| 语言 | theater | interior | table-board |

### Blockout 规则

- 可见框：`x ∈ [-7.6, 7.6]`，`z ∈ [-6.4, 6.4]`；CameraRig 未修改。
- 默认 focal：board `[0,1.55,-5.1]`，7.0×3.4×0.14；table-board 7.2×3.6；artifact/apparatus `[0,0.16,-5.35]`，3.0×2.8×3.0。
- UI 安全区：top 16%、bottom 13%、left/right 7%。
- 检查项：focal 在可见框内、focal 横向居中、focal 与教学/交互对象间距、focal 前方中央通道遮挡、实体边界、重要实体 AABB 投影重叠、路线节点间距、路线净空。
- 布局未通过时 `assetAssembly` 为 `blocked`，必须先修正灰盒，不能继续装配正式资产。

### HTTP

```text
GET  /api/scene-design/schema
POST /api/scene-design
POST /api/scene-design/compile
POST /api/scene-design/validate
```

`POST /api/scene-design` 接收：

```json
{
  "learningDesign": { "...": "Agent A 的 LearningDesign" },
  "gameDesign": { "...": "Agent B 的 GameDesignSpec" },
  "maxAttempts": 2
}
```

返回 `design`、`quality`、`summary`、`model`、`usage`、`fallback`。

### 测试

```bash
npm run test:scene-design
npm run test:scene-design:live
npm run export:scene-design-schema
node scripts/build-scene-spec-fixtures.mjs
node scripts/shot-scene-design.mjs
```

真实样例与报告：

```text
data/scene-design-tests/<subject>/{design,audit,validation,summary,result,game-spec}.json
data/scene-design-test-report.json
SceneDesign-接口说明.md
SceneDesign-测试报告.md
SceneDesign-截图/
```

当前六学科真实 LLM 结果为 6/6 无阻断；数学与编程为 `pass`，物理、化学、历史、语言为 `review`，原因是 Game Design 中尚有 `planned` 任务（`all-nonplayable`），Scene Design 不把它们伪造成可玩。六学科 `game-spec` 均通过 `scripts/check-game-spec.mjs`，运行时截图已由 Playwright 生成。
