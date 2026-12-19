# 秩域 · 主元盆地 — Godot 4 Web 垂直切片

课程平台通过 `world-design-app/server.js` 的 `/play/` 使用同一播放器。生成课程使用 `?world=<worldId>`，从已发布世界接口加载数据。Web 导出使用 `web-shell.html`。旧的秩域地图仍可在课程列表中试玩。

独立 Godot 4.7.2 客户端，按方案 A 新建。**不修改** Three.js 项目、不修改 `WorldSpec`、不修改 `Learning Design / Game Design`。

## 直接打开 Web 版

本机已构建并启动静态服务器：

**http://127.0.0.1:8777/index.html**

如果链接失效，在工程根目录重新启动：

```powershell
python -m http.server 8777 --bind 127.0.0.1 --directory G:\组件测试\godot-client\build\web
```

然后打开 `http://127.0.0.1:8777/index.html`。不要直接双击 `index.html`，WebAssembly 需要 HTTP 服务。

## 河湾学苑 V2 固定世界

固定世界底座 `world.shell.hewang` 已接入同一播放器：

`http://127.0.0.1:8777/index.html?world=world.shell.hewang`

- 12 个浮空岛/区域（世界尺度 ×1.45）、36 个真实设施、22 个 NPC 固定锚点、10 个环境 NPC、16 个探索点、9 桥、6 传送。
- 小地图/完整世界地图：`M`；全景：`F4`；NPC/设施交互：`E`。
- 演示课程：化学导师 → 化学实验台（`lesson.shell.chemistry-bonds`）。
- 固定层数据：`data/world-shell-v2/`；运行时：`scripts/world_shell/`。
- 设计与验收文档：`../integration/world-shell-v2/README.md`。
- QA 巡视：`F5` 化学演示区；`F6` 中央、`F7` 火山、`F8` 雪山、`F9` 科学、`F10` 工坊、`F11` 自然、`F12` 历史。

## 操作

| 输入 | 动作 |
|---|---|
| `WASD` / 方向键 | 移动（相对相机方向） |
| `Shift` | 奔跑 |
| `E` | 与最近对象交互 |
| `Esc` | 关闭对话 / 教学活动 |
| `F3` | 显示/隐藏调试信息 |

教学活动的选项、提交按钮都需要鼠标实际点击；这不是播放动画。

### 验收快捷键（仅用于 QA，正常玩法不需要）

> 以下旧版竖切快捷键只适用于 `world.rank-basin`；河湾学苑 V2 使用上面的 F4–F12。

户外：`F6` 展厅东门、`F7` 阿岚、`F8` 地图碑、`F9` 直接进入室内、`F10` 打印位置/最近交互物。

室内：`F6` 出口传送门、`F8` 澄、`F9` 行变换卡桌、`F10` 矩阵整备台。

## 竖切流程

1. 出生在南岸渡口，与阿岚交谈，接受 `quest.00.dock-briefing`。
2. 查看西侧地图碑，获得巡检徽章，展厅东门解锁。
3. 沿主路穿过主元广场，从东门进入主元展厅。
4. 与澄交谈，接受 `quest.01.pivot-record`。
5. 行变换卡桌：找出“某行乘以 0”这张非法初等行变换卡。
6. 矩阵整备台：按 `R1↔R2 → R3−2R1 → R3−0.5R2` 化成行阶梯形，计算主元数，提交 `r(A)=3`。
7. 回澄处提交秩记录单，任务完成；可从出口返回户外原位置。

## 数据合同

`data/world-spec.json` 是 `WorldDesign-矩阵的秩/WorldSpec-矩阵的秩.json` 的原样副本。运行期只通过 `scripts/autoload/WorldAdapter.gd` 读取：

```
WorldSpec JSON
  → WorldAdapter（校验/索引）
  → WorldManager
  → TerrainBuilder / BuildingLoader / NPCManager / InteriorBuilder
  → Player / Camera / Interaction / HUD / QuestManager
```

地图坐标、NPC 位置、任务位置不在脚本里另写一份。

## 资产

`assets/models/` 包含 WorldSpec 引用的 54 个 GLB（来自 `assets/approved/`，CC0 为主，许可证见 `assets/licenses/`）。竖切实际使用其中若干建筑套件、家具、设备与交互物；角色没有正式模型，按 WorldSpec 的 `placeholder` 使用程序化胶囊体，这是缺失资产而不是随机替换。

字体为 LXGW WenKai（OFL），见 `assets/fonts/OFL.txt`。

## Web 导出

导出预设：`Web`，单线程，`gl_compatibility`。目标：

```powershell
& 'D:\App\godot\Godot_v4.7.2-stable_win64_console.exe' --headless --path 'G:\组件测试\godot-client' --export-release 'Web' 'build/web/index.html'
```

Web 导出需要匹配版本的 export templates，放在 `%APPDATA%\Godot\export_templates\4.7.2.stable\`。

**当前包**：`build/web/index.html` + `index.js` 279,815 B + `index.wasm` 39,514,754 B + `index.pck` 约 17.31 MB。

## 已验收

在 Chrome + Playwright 的真实 Web 运行中，实际点击走通：

`阿岚接 quest.00 → 地图碑 → 徽章 → 东门 → 室内 → 澄接 quest.01 → 行变换卡桌判定 → 矩阵整备台三步消元 + 主元计数 → 回澄提交 → 出口返回户外`

控制台确认：

```
Godot Engine v4.7.2.stable.official.ed1daf0bf
OpenGL API OpenGL ES 3.0 (WebGL 2.0) - Compatibility - single-threaded
[WorldAdapter] WorldSpec OK
[Quest] q00 completed badge item.inspector-badge; portal unlocked
[Quest] q01 activity act.02.echelon-console complete rank=3 pivots=1,2,3
[Quest] q01 completed r(A)=3 pivots=1,2,3
[Scene] exit interior, return=(-17.3, 0.2, 6.0)
```

## 已知边界

- 只实现 3 个户外区域，不实现全部 7 个区域。
- NPC 直接碰撞 + 直接移动，尚未烘焙 NavigationMesh；NavigationBuilder 的完整导航图在下一阶段接入。
- 教学交互是竖切级的真实判定（行变换合法性 + 行阶梯形主元计数），不是完整课程引擎。
- 角色模型缺失，使用 WorldSpec 占位体。
- 字体尚未子集化，首包仍包含约 25.9 MB 字体；下一阶段可做子集化。
- 对话逻辑目前在 `HUD.gd`，尚未拆出独立 DialogueManager，AI 后端未接入。
