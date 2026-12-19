# Godot Runtime Integration 验收报告

- 项目根：`G:\组件测试`
- 引擎：`D:\App\godot\Godot_v4.7.2-stable_win64_console.exe`（Godot 4.7.2-stable，GL Compatibility）
- Web 静态服务：`http://127.0.0.1:8777`（根目录 `godot-client/build/web`）
- 验收时间：2026-12-06（Asia/Shanghai）
- 结论口径：**PASS** = headless 无 SCRIPT ERROR/ERROR 且浏览器截图与 `mode=` 日志一致；**PARTIAL** = 代码链路就绪但外部依赖（Generator 模板 bundle）未就位；**FAIL** = 实测报错。

## 1. 总览

| 验收项 | 状态 | 证据 |
| --- | --- | --- |
| rank-basin legacy 零回归（原地图/任务/对话） | **PASS** | `integration/evidence/legacy-rank-basin.png`；headless 日志 `mode=legacy` |
| 同一 Runtime 加载第二世界 physics.mechanics（generic） | **PASS** | `integration/evidence/physics-mechanics.png`；headless 日志 `mode=generic`，来源每世界 bundle 副本 |
| Web 重导出与选择页 | **PASS** | `godot-client/build/web/`；`integration/evidence/worlds-index.png` |
| 存档 / 刷新恢复 / ≥5s 节流保存链路 | **PASS** | WorldState 权威字段落盘 8787；save-restore-test.mjs 7/7 PASS；见第 4、4.5 节 |
| 六模板玩法闭环（真实加载 / 任务 / 活动判定 / 室内往返） | **PASS** | 玩法驱动器 headless 实测 6/6：每世界 11/11 活动、2/2 任务完成、2 次室内往返；汇总 `integration/evidence/gameplay-summary.json`，面板截图 `integration/evidence/tpl-academy-activity.png` |
| 物理 bundle（world.physics.mechanics）接入 | **PASS** | 2 区域 / 1 任务 / 2 活动 / 20 资产，generic 启动成功 |

## 2. 运行命令（实测使用）

### 2.1 发布 bundle（publish-world.mjs）

```powershell
# rank-basin（默认启动 bundle；legacy）
node godot-client/tools/publish-world.mjs --bundle architecture/world-generation/build/world.rank-basin/bundle.json

# physics.mechanics（generic；每世界副本，不抢占默认 bundle.json）
node godot-client/tools/publish-world.mjs --bundle architecture/world-generation/build/world.physics.mechanics/bundle.json
```

发布产物（允许写入）：
- `godot-client/data/bundle.json`（仅 rank-basin 覆盖默认件）
- `godot-client/data/bundle.<worldId>.json`（每世界 bundle 副本）
- `godot-client/data/asset-manifest-world.<worldId>.json`（按世界隔离清单）
- `godot-client/data/worlds.json` 与 `godot-client/build/web/worlds.json`（世界索引，upsert by worldId）
- `godot-client/build/web/templates-index.json`（模板索引副本）

### 2.2 headless 启动验证

```powershell
# legacy（默认 bundle.json）
Godot_v4.7.2-stable_win64_console.exe --headless --path godot-client --quit-after 6

# generic 第二世界（桌面命令行参数）
Godot_v4.7.2-stable_win64_console.exe --headless --path godot-client --quit-after 6 -- --world=world.physics.mechanics

# 模板世界缺失回退验证（bundle 不存在 → 回退 rank-basin，不黑屏）
Godot_v4.7.2-stable_win64_console.exe --headless --path godot-client --quit-after 4 -- --world=world.template.academy
```

### 2.3 Web 导出与截图

```powershell
Godot_v4.7.2-stable_win64_console.exe --headless --path godot-client --export-release Web build/web/index.html
node godot-client/tools/shot-runtime.mjs   # Playwright 截图 + 浏览器 console 落盘
```

## 3. 改动 / 新增文件

### 3.1 修改（既有脚本，改动前已备份至 `integration/backups/20261206-105240-runtime/`）

| 文件 | 职责 |
| --- | --- |
| `godot-client/scripts/autoload/WorldAdapter.gd` | bundle 唯一读取入口；新增 `load_bundle_from_path()`、`select_world()`、`get_selected_world_id/get_selected_bundle_path()`、`get_knowledge_slot()`；查询参数选世界，失败回退默认 bundle；资产清单取 bundle 内嵌 `assetManifest` |
| `godot-client/scripts/autoload/GameState.gd` | 扩展 `flags/activities/restored_player/pending_interior_spawn`；`capture_snapshot()` / `apply_snapshot()` 真实落盘与恢复 |
| `godot-client/scripts/autoload/SceneRouter.gd` | 双模室内路由：legacy `interior.pivot-gallery` 走 PivotGallery.tscn，其余走 GenericInterior.tscn |
| `godot-client/scripts/world/OutdoorWorld.gd` | 双模分派装配；消费存档恢复位置；位置漂移超阈值 `mark_dirty()` |
| `godot-client/scripts/world/InteriorWorld.gd` | 室内 ID 读 GameState；保留 legacy 调试键 |
| `godot-client/scripts/ui/HUD.gd` | 保留 legacy 硬编码对话/小游戏；追加 generic 对话、活动面板、模板三判定器面板；`_mark_save_dirty()` 接入存档 |
| `godot-client/scripts/player/PlayerController.gd` | 移动/奔跑速度覆盖为 WorldAdapter 读数 |
| `godot-client/scripts/interaction/NPCInteractable.gd` | generic 对话入口；交谈置 `flag.talked` |
| `godot-client/scripts/interaction/PortalInteractable.gd` | generic 场景/区域传送；进入室内置 `flag.building-entered` |
| `godot-client/scripts/interaction/StationInteractable.gd` | 双模活动站；按交互物 kind 置 `flag.map-inspected` / `flag.extension-marker` |
| `godot-client/project.godot` | autoload 注册 `SaveClient`（顺序：WorldAdapter → GameState → SaveClient → QuestManager → SceneRouter） |

### 3.2 新增

| 文件 | 职责 |
| --- | --- |
| `godot-client/scripts/autoload/SaveClient.gd` | 存档/恢复/≥5s 节流；Web fetch 8787 失败降级 localStorage / `user://saves/` |
| `godot-client/scripts/quest/QuestRuntime.gd` | generic 任务状态机（spec objectives/activityIds/rewards），状态写 GameState |
| `godot-client/scripts/quest/ActivityRegistry.gd` | 判定分发：`dialogue.flags` / `sort` / `numeric-input` / `choice` / `template.orientation` / `template.extension-marker` / `template.slot-probe`；未知 validator 降级记录不崩溃 |
| `godot-client/scripts/world/GenericWorldBuilder.gd` | generic 户外数据驱动装配；未知 assetId 回退几何 + warning |
| `godot-client/scripts/world/GenericInteriorBuilder.gd` | generic 室内 layoutObjects 装配 |
| `godot-client/scripts/world/GenericInteriorWorld.gd` | 通用室内场景脚本 |
| `godot-client/scenes/interiors/GenericInterior.tscn` | 通用室内场景 |
| `godot-client/scenes/template/TemplateWorld.tscn` | 模板世界户外场景（复用 OutdoorWorld.gd 通用装配路径）；`data/templates/index.json` 的 `entryScene` 指向它，已真实存在 |
| `godot-client/tools/publish-world.mjs` | 发布工具（只读主清单，见第 7 节） |
| `godot-client/tools/shot-runtime.mjs` | Playwright 截图与 console 采集 |
| `godot-client/tools/gameplay-drive.gd` | headless 玩法闭环驱动器：复用真实 WorldAdapter / QuestRuntime / ActivityRegistry / SceneRouter，输出单世界玩法证据 JSON |
| `integration/tools/gameplay-drive-runner.mjs` | 六模板批跑驱动器并汇总 `gameplay-summary.json` |
| `integration/tools/shot-academy-activity.mjs` | Playwright 采集 academy 真实 HUD 活动面板截图 |
| `godot-client/build/web/worlds.html` | 世界选择页：合并 `worlds.json`（运行时世界）与 `templates-index.json`（六模板），不硬编码地图数据 |

## 4. SaveClient 存档 / 恢复 / 节流调用链（函数 → 调用点 文件:行号）

### 4.1 启动恢复（测试 7「刷新恢复」链路）

1. `SaveClient._ready()` — `godot-client/scripts/autoload/SaveClient.gd:19`
2. → `SaveClient._restore()` — `SaveClient.gd:228`（远端拉取 `_pull_remote()` `SaveClient.gd:204`；本地回退 `_read_local()` `SaveClient.gd:166`）
3. → `GameState.apply_snapshot(snapshot)` — `SaveClient.gd:236`（定义 `GameState.gd:149`；形状归一化 `_normalize_quests/activities/evidence` `GameState.gd:168/186/204`）
4. → `OutdoorWorld._await_restore()` 等待 `restore_completed`（`OutdoorWorld.gd:41`，调用点 `OutdoorWorld.gd:33`）后 `OutdoorWorld._spawn_player()` 消费 `GameState.restored_player`（position/facing）— `OutdoorWorld.gd:91-101`

### 4.2 主动保存（对话效果 / 活动完成）

- `HUD._mark_save_dirty()` — `godot-client/scripts/ui/HUD.gd:785`
- → `SaveClient.request_save()` — `SaveClient.gd:31`
- 调用点：`HUD.gd:845`（对话 set-flag 效果）、`HUD.gd:871`（对话接取任务）、`HUD.gd:1163`（generic 活动通过）、`HUD.gd:1175`（降级记录）

### 4.3 位置漂移节流保存（≥5s）

- `OutdoorWorld.gd:140` 漂移超过 2.0m → `SaveClient.mark_dirty()` — `SaveClient.gd:25`
- `SaveClient._process()` — `SaveClient.gd:32` → `_flush_if_due()` — `SaveClient.gd:35`（间隔 `SAVE_THROTTLE_SECONDS = 5.0`，`SaveClient.gd:10`）
- → `save_state()` — `SaveClient.gd:47` → `GameState.capture_snapshot(world_id, _save_id)`（定义 `GameState.gd:133`）；随后 `_to_world_state()` `SaveClient.gd:58` 补全权威字段，`_persist_local()` `SaveClient.gd:150` 落本地，`_push_remote()` `SaveClient.gd:191` 推送 8787

### 4.4 快照字段

`capture_snapshot` 产出：`player{scene,position,facing}` / `quests` / `activities` / `flags` / `evidence` / `inventory`；`apply_snapshot` 逐项回灌。存档按 `worldId` 隔离（localStorage 键 `godot-save-<worldId>`，本地文件 `user://saves/<worldId>.json`）。

### 4.5 WorldState 权威落盘与刷新恢复实测（2026-12-06 补）

**补全规则**（`_to_world_state()` `SaveClient.gd:58`）：
- 身份/版本：`schemaVersion=world-state/1.0`；`worldId` 取当前世界；`worldVersion` 读 bundle `worldSpec.worldVersion`（缺省 `1.0.0`）；`worldRevision` 读 bundle 顶层 `worldRevision`，回退 `worldSpec.revision`，缺省 `0`；`stateVersion=1.0.0`；`saveId=save-<worldId>`；`createdAt` 保留上次存档时间，`updatedAt` 取当前 ISO-8601（+08:00）。
- quests：`{status, objectiveStates:{<objId>:{status: completed|learning}}}`；activities：`{status, attempts, evidenceIds:[]}`；evidence：`{collected:true, payload:<原证据体>}`；`regions/assessments={}`；`learning={objectives:[], knowledgePoints:{}, summary:{}}`；`appliedPatches=[]`。
- 本地与远端保存同一份完整 WorldState；`apply_snapshot` 兼容新 WorldState 与旧局部快照（`_normalize_quests/_normalize_activities/_normalize_evidence` `GameState.gd:168/186/204`），不因字段变更报错。

**推送顺序**（`_push_remote()` `SaveClient.gd:191`）：先 `PUT /api/saves/<saveId>?worldId=<worldId>`，404 回落 `POST /api/saves`；非 2xx 仍降级 localStorage / `user://`。

**服务端落盘路径**：`world-design-app/data/saves/world.physics.mechanics/save-world.physics.mechanics.json`（信封 + 权威 state + 投影；SHA-256 checksum）。

**验证脚本**：`node integration/tools/save-restore-test.mjs`（Playwright headless + swiftshader）。结果 **7 PASS / 0 FAIL**：

| # | 检查项 | 结果 |
| --- | --- | --- |
| 1 | SaveClient 真实写档（`[SaveClient] saved world=world.physics.mechanics quests=2 activities=0`） | PASS |
| 2 | 服务端存在该世界存档（saveId `save-world.physics.mechanics`，count=1） | PASS |
| 3 | 存档读回含权威 WorldState 字段（200，worldId 匹配，scene `region.mechanics-plaza`） | PASS |
| 4 | 服务端改写位置成功（PUT 200） | PASS |
| 5 | 跨世界读取隔离（按 OTHER worldId 读取返回 404） | PASS |
| 6 | 刷新后触发存档恢复（`[SaveClient] restored save ...`） | PASS |
| 7 | 刷新后玩家位置 = 服务端写入值（spawn `(7.0, 0.08, 21.0)`，误差 <0.5） | PASS |

证据：`integration/evidence/save-restore-result.json`、`integration/evidence/refresh-restore.png`。

**本轮修复的链路缺陷**：
- 远端拉取的 JS Promise 在 GDScript 侧未被等待，导致回退本地：`_pull_remote()` 改为启动 fetch 后轮询 `window.__godotSaveRestore`，结果以 JSON 字符串回传再 `JSON.parse_string`（`SaveClient.gd:204-224`）。
- 场景出生早于存档返回：`OutdoorWorld` 在 `_spawn_player()` 前 `await SaveClient.restore_completed`（`OutdoorWorld.gd:33/41`）。
- 附带修正：pull 脚本 URL 未加引号触发 `SyntaxError: missing ) after argument list`；本地存储对已序列化 body 二次编码。
## 5. 运行证据

### 5.1 headless 日志（无 SCRIPT ERROR / Parse Error / ERROR）

**legacy — `godot-client/build/headless-legacy-boot.log`：**

```
[WorldAdapter] bundle OK: world.rank-basin | mode=legacy | path=res://data/bundle.json | { "regions": 7, "buildings": 5, "interiors": 3, "npcs": 6, "quests": 7, "activities": 9, "interactables": 23, "portals": 6, "paths": 10, "landmarks": 6, "assetReferences": 54, "learningMappings": 4, "dialogues": 0 }
[SaveClient] 无历史存档，使用新会话
[SaveClient] ready world=world.rank-basin throttle=5s
[Scene] outdoor ready mode=legacy world=world.rank-basin spawn=(0.0, 0.08, 34.0)
```

**generic（physics）— `godot-client/build/headless-physics-boot.log`：**

```
[WorldAdapter] bundle OK: world.physics.mechanics | mode=generic | path=res://data/bundle.world.physics.mechanics.json | { "regions": 2, "buildings": 1, "interiors": 1, "npcs": 1, "quests": 1, "activities": 2, "interactables": 2, "portals": 2, "paths": 1, "landmarks": 1, "assetReferences": 20, "learningMappings": 1, "dialogues": 1 }
[SaveClient] 无历史存档，使用新会话
[SaveClient] ready world=world.physics.mechanics throttle=5s
[Scene] outdoor ready mode=generic world=world.physics.mechanics spawn=(0.0, 0.08, 34.0)
```

**模板缺失回退（不黑屏）：**

```
ERROR: [WorldAdapter] 未找到世界 bundle: res://data/templates/bundles/academy.bundle.json（world=world.template.academy），回退默认 bundle
[WorldAdapter] bundle OK: world.rank-basin | mode=legacy | path=res://data/bundle.json | ...
[Scene] outdoor ready mode=legacy world=world.rank-basin spawn=(0.0, 0.08, 34.0)
```

### 5.2 浏览器（Playwright）console 与截图

采集汇总：`integration/evidence/runtime-console-log.json`

| 世界 | 截图绝对路径 | 浏览器 console 关键行 | 状态 |
| --- | --- | --- | --- |
| world.rank-basin（legacy） | `G:\组件测试\integration\evidence\legacy-rank-basin.png` | `[WorldAdapter] bundle OK: world.rank-basin | mode=legacy | path=res://data/bundle.json ...`；`[Scene] outdoor ready mode=legacy world=world.rank-basin`；`[SaveClient] saved world=world.rank-basin quests=2 activities=0` | PASS |
| world.physics.mechanics（generic） | `G:\组件测试\integration\evidence\physics-mechanics.png` | `[WorldAdapter] bundle OK: world.physics.mechanics | mode=generic | path=res://data/bundle.world.physics.mechanics.json ...`；`[Scene] outdoor ready mode=generic world=world.physics.mechanics` | PASS |
| 选择页 | `G:\组件测试\integration\evidence\worlds-index.png` | 页面合并 2 个运行时世界 + 6 张模板卡片（截图为 bundle 发布前采集；模板玩法闭环实测见第 6 节） | PASS |

说明：8787 后端已在跑（健康检查 200，日志 `integration/evidence/backend-8787.out.log`）；存档权威 WorldState 已真实落盘并通过第 4.5 节 7/7 实测。浏览器 console 偶发的 `net::ERR_CONNECTION_REFUSED` 仅在后端未启动时出现，此时按设计降级 localStorage / `user://`，不影响世界装配。

### 5.3 worlds.json 索引（实测）

- `world.rank-basin`：mode=`legacy`，worldRevision=`0`，bundlePath=`data/bundle.world.rank-basin.json`，54 资产
- `world.physics.mechanics`：mode=`generic`，worldRevision=`0`，bundlePath=`data/bundle.world.physics.mechanics.json`，20 资产
- `worldRevision` 直接读 bundle 顶层 `worldRevision`，缺省 `0`；不再用不存在字段猜测。

## 6. 六模板玩法闭环实测（PASS）

### 6.1 实测方式（真实代码路径，非 mock）

新增 headless 驱动器 `godot-client/tools/gameplay-drive.gd`，六模板批跑汇总脚本 `integration/tools/gameplay-drive-runner.mjs`。驱动器不复制判定逻辑，全部复用运行时同一实例 / 同一 API：

- 经 `WorldAdapter.select_world(worldId)`（`scripts/autoload/WorldAdapter.gd:40`）加载真实 bundle；
- 实例化真实 `QuestRuntime`（`scripts/quest/QuestRuntime.gd:56` `accept_quest`、`:84` `complete_activity`），判定分发走静态 `ActivityRegistry.validate`（`scripts/quest/ActivityRegistry.gd:34`）；
- 逐活动按 kind 从 spec 的 probe / options / answer / objectives 取输入，调真实 validator；`ok` 后写 `GameState` 活动态并回灌任务目标；前置任务解锁后再回灌一轮已完成活动，确保后续任务目标落账；
- 逐 portal 走真实 `SceneRouter.enter_interior`（`scripts/autoload/SceneRouter.gd:13`）/ `exit_interior`（`:27`）链路，校验 `pending_interior_spawn` 与 `current_interior_id` 进入 / 返回；
- 未注册 validator 记 SKIPPED 并计入 PARTIAL，不伪造完成；本轮六世界均无 SKIPPED。

命令：

```
# 单世界 headless 驱动器
Godot_v4.7.2-stable_win64_console.exe --headless --path godot-client \
  --script res://tools/gameplay-drive.gd -- --world=world.template.academy
# 六模板批跑并写汇总
node integration/tools/gameplay-drive-runner.mjs
```

### 6.2 六模板实测结果（2026-12-06）

汇总：`integration/evidence/gameplay-summary.json`；单世界证据 `integration/evidence/gameplay-<suffix>.json`（每步 PASS/FAIL/SKIPPED、判定 feedback、evidence、首错信息均在 `steps` 数组）。

| worldId | 活动 PASS/总 | 任务 PASS/总 | 室内往返 | SKIPPED / 未覆盖 kind | 证据文件 |
| --- | --- | --- | --- | --- | --- |
| world.template.academy | 11/11 | 2/2 | 2 次进入+返回（另 2 个出口门为户外往返） | 无 | `integration/evidence/gameplay-academy.json` |
| world.template.laboratory | 11/11 | 2/2 | 2 次进入+返回（另 2 个出口门为户外往返） | 无 | `integration/evidence/gameplay-laboratory.json` |
| world.template.workshop | 11/11 | 2/2 | 2 次进入+返回（另 2 个出口门为户外往返） | 无 | `integration/evidence/gameplay-workshop.json` |
| world.template.historic | 11/11 | 2/2 | 2 次进入+返回（另 2 个出口门为户外往返） | 无 | `integration/evidence/gameplay-historic.json` |
| world.template.nature | 11/11 | 2/2 | 2 次进入+返回（另 2 个出口门为户外往返） | 无 | `integration/evidence/gameplay-nature.json` |
| world.template.nexus | 11/11 | 2/2 | 2 次进入+返回（另 2 个出口门为户外往返） | 无 | `integration/evidence/gameplay-nexus.json` |

每世界 11 个活动的 validator 分布：`dialogue.flags`×5、`template.orientation`×1、`template.extension-marker`×1、`template.slot-probe`×4；全部已注册，本轮合计 0 SKIPPED、0 降级（`degraded`）、0 FAIL，首错信息为空。

### 6.3 浏览器真实活动面板截图

- `integration/evidence/tpl-academy-activity.png`：Playwright 进入 `index.html?world=world.template.academy`，经 `HUD.open_activity` → `_open_generic_activity` 真实路径打开 `act.academy.slot-a`（判定器 `template.slot-probe`）；面板含探针提问「图书馆前庭最适合先接入哪类学习活动？」、三个探针选项与「关闭」按钮，左侧任务面板、右上小地图同为真实 HUD。采集脚本：`integration/tools/shot-academy-activity.mjs`。
- 截图时走位不可控，临时挂了 F4 调试键直接调用 `open_activity`（仅本次验收用）；截图完成后已从 `HUD.gd` 撤销该临时键，并重新导出 Web，工程内不残留该调试入口。

### 6.4 运行时链路（保留说明）

- **加载器**：`WorldAdapter.select_world` / `load_bundle_from_path`；`?world=world.template.<suffix>`（Web）或 `--world=...`（桌面）命中模板目录；候选路径 `res://data/templates/bundles/<suffix>.bundle.json`，兼容 `tpl.<suffix>.bundle.json`；缺失打印明确 error 并回退 rank-basin。
- **场景**：`godot-client/scenes/template/TemplateWorld.tscn`，挂 `OutdoorWorld.gd`，走 GenericWorldBuilder 通用装配（7 区域 / 2 室内 / 4 建筑 / 5 NPC / 2 任务 / 11 活动由 bundle 快照驱动）。
- **选择页**：`worlds.html` 读 `templates-index.json` 渲染六张卡片，跳转 `index.html?world=<worldId>`；数据来自索引文件，未硬编码实体。
- **判定器**（ActivityRegistry 已注册）：
  - `template.orientation`：三条件 flag —— 交谈 `flag.talked`、看图碑 `flag.map-inspected`、进入建筑 `flag.building-entered`；任一缺失返回未满足条件。
  - `template.extension-marker`：到达扩展台地标记 `flag.extension-marker`。
  - `template.slot-probe`：按活动 `interactableId`/`slotId` 关联知识槽，读 `probe.prompt/options/answer/success/failure`，按 `choiceIndex` 对答案；复用 choice 判定语义。
  - 未注册 validator 仍降级记录（`degraded: true`），不崩溃。

## 7. 文件所有权与主清单事故

### 7.1 事故经过（本模块历史操作，如实记录）

- **写入命令**（仅执行一次，未重跑）：
  ```powershell
  # cwd: G:\组件测试
  node godot-client/tools/publish-world.mjs --bundle architecture/world-generation/build/world.rank-basin/bundle.json
  ```
- **时间**：2026-12-06 11:05:14（本地；`data/bundle.json`、`data/worlds.json` 时间戳同刻）。
- **根因**：旧版 `publish-world.mjs` 把 `bundle.assetManifest`（54 条 rank-basin 子集）直接覆盖写到全局冻结清单 `godot-client/data/asset-manifest.json`，使其从 138 条 / schema 1.1.0 变为 54 条 / 159909 字节。运行时资产解析本应只依赖 bundle 内嵌 `assetManifest`，主清单是模板批次导出器负责的全局库，不应由单世界发布工具改写。
- **恢复**：主 Agent 于 11:06:56 接管恢复为 138 条；11:15:10 并行模板批次导出器归一化后再次重生成（当前复核：138 条、schema 1.1.0、449860 字节、mtime 11:15:10）。本模块未写过 `assets/models/*.glb`。

### 7.2 已删除 / 固化的写入路径

现版 `publish-world.mjs`（`godot-client/tools/publish-world.mjs`）：
- **彻底删除**对 `godot-client/data/asset-manifest.json` 的任何 `writeFileSync` / 重生成 / 格式化；代码中该文件名仅出现在注释与只读说明里。
- 只写：`data/bundle.json`（仅 rank-basin）、`data/bundle.<worldId>.json`、`data/asset-manifest-world.<worldId>.json`、`data/worlds.json`、`build/web/worlds.json`、`build/web/templates-index.json`。
- 运行时资产解析：bundle 存在时只读 bundle 内嵌 `assetManifest`；主清单仅在 legacy `world-spec.json` 回退分支被**读取**，从不写入。

### 7.3 后续只读约束（本模块遵守）

- `godot-client/data/asset-manifest.json`：只读冻结，不写 / 不重生成 / 不改字节。
- `godot-client/assets/models/*.glb`：只读，不复制 / 不覆盖。
- `architecture/**`、`world-design-app/**`：不在本模块写入范围；不改 WorldSpec 源文件；不删除既有脚本 / 场景 / 功能。

## 8. 保留的 legacy 硬编码清单及原因

以下为《秩域》原路线保留项，**仅 legacy 模式**走这些分支；generic 路径全部数据驱动读 bundle：

| 硬编码项 | 位置 | 保留原因 |
| --- | --- | --- |
| 阿岚 / 阿城对话文案 | `HUD.gd:401` `open_npc_dialogue` → `_open_alan_dialogue`（418）/ `_open_cheng_dialogue`（435） | legacy 原对话零回归；bundle `dialogues=0`，无 generic 对话可替代 |
| 行变换卡桌小游戏 | `HUD.gd:546` `_build_rowop_activity`（`act.01.row-op-sort`） | legacy 原教学活动；判定由 QuestManager Q01 状态机驱动 |
| 矩阵整备台小游戏 | `HUD.gd:583` `_build_matrix_activity`（`act.02.echelon-console`） | 同上；矩阵初值与行阶梯步骤为 legacy 教学内容 |
| Q00/Q01 任务常量 | `QuestManager.gd` / `GameState.gd:9-11`（`quest.00.dock-briefing`、`quest.01.pivot-record`、`ev.rank-record`） | legacy 任务种子与证据名；generic 任务由 QuestRuntime 按 bundle quests 驱动 |

## 9. 已知限制与剩余项

1. **通用室内**：室内穿越链路已由玩法驱动器 headless 覆盖——每世界 2 个室内 portal 进入后成功返回（见 6.2）；浏览器侧室内场景截图本轮仍未采集，待后续补图。
2. **physics 活动判定器**：`act.01.force-assembly`（`submit.payload`）、`act.02.motion-sort`（`classify.labels`）为未注册 validator，按降级记录入账，不做临场判分；接入对应判定器后可转为实判。
3. **模板六世界**：已按玩法驱动器实测转 PASS（第 6 节）；六世界 11 活动 / 2 任务 / 室内往返均通过，本轮无未覆盖 kind。
4. **远端存档 API**：8787 已接入并实测落盘（第 4.5 节）；API 不可用时 SaveClient 自动降级 localStorage / `user://`，恢复链路不黑屏。
5. 临时探针脚本 `probe_check.gd` 已从工程删除并在最近一次 Web 导出前剔除。