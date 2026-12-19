#!/usr/bin/env python3
"""Build per-grammar asset kits from the CC0 packs in 资源包/.

Each kit is a small set of GLB models (+ one shared texture and one concept
backdrop) that the world planner can reference for a given grammar. The
script only reads zips and writes into public/game/assets/; it does not touch
content/asset-catalog.json (a separate merge step does that).
"""

from __future__ import annotations

import argparse
import json
import shutil
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT.parent / "资源包"
MODEL_DIR = ROOT / "public/game/assets/models"
IMAGE_DIR = ROOT / "public/game/assets/images"

KITS = [
    {
        "grammar": "workshop",
        "title": "工坊产线",
        "backdrop": ("workshop-line-backdrop.jpg", "工坊产线概念图",
                      "工坊场景的整体基调参考：传送带、机械臂、料斗与暖色工业光。"),
        "models": [
            ("kenney_factory-kit.zip", "conveyor-stripe", "conveyor-stripe", "条纹传送带",
             "把工件按工序送到下一工位的传送带，适合承载顺序与节拍任务。",
             ["conveyor", "factory", "传送带", "工坊", "工序", "流水线"]),
            ("kenney_factory-kit.zip", "robot-arm-a", "robot-arm", "装配机械臂",
             "单臂装配工位，可承载取件、对准与放置操作。",
             ["robot", "arm", "机械臂", "装配", "工坊", "操作"]),
            ("kenney_factory-kit.zip", "machine-window", "machine-window", "观察窗机床",
             "带观察窗的加工机床，适合展示参数改变后的加工结果。",
             ["machine", "机床", "加工", "参数", "工坊", "观察"]),
            ("kenney_factory-kit.zip", "hopper-high-square", "hopper-high-square", "高位料斗",
             "把原料送入产线的料斗，可表示输入、批料与供给条件。",
             ["hopper", "料斗", "原料", "供给", "工坊", "批料"]),
            ("kenney_factory-kit.zip", "crane", "crane", "车间吊运机",
             "移动重物的吊运设备，适合做工序顺序与安全边界任务。",
             ["crane", "吊运", "工序", "安全", "工坊", "重物"]),
            ("kenney_factory-kit.zip", "box-small", "box-small", "周转箱",
             "可搬运的周转箱，用作工件、半成品或证据载体。",
             ["box", "crate", "周转箱", "工件", "半成品", "工坊"]),
            ("kenney_factory-kit.zip", "screen-hanging-wide", "screen-hanging-wide", "车间看板",
             "悬挂在产线上方的看板，用于显示工序、参数或状态。",
             ["screen", "看板", "状态", "工序", "工坊", "显示"]),
        ],
    },
    {
        "grammar": "museum",
        "title": "博物馆",
        "backdrop": ("museum-gallery-backdrop.jpg", "博物馆展厅概念图",
                      "博物馆场景的整体基调参考：拱门、雕像展项、长椅与柔和展陈光。"),
        "models": [
            ("kenney_nature-kit.zip", "statue_obelisk", "statue-obelisk", "方尖碑展项",
             "博物馆中庭的方尖碑展项，适合做导览与年代对照。",
             ["statue", "obelisk", "方尖碑", "博物馆", "展项", "导览"]),
            ("kenney_nature-kit.zip", "statue_column", "statue-column", "柱式雕像展项",
             "柱式雕塑展项，适合做风格、材料与修复对比。",
             ["statue", "column", "柱式", "雕像", "博物馆", "修复"]),
            ("kenney_nature-kit.zip", "statue_head", "statue-head", "头像展项",
             "可近距离观察的头像展项，适合做细节观察与描述任务。",
             ["statue", "head", "头像", "博物馆", "观察", "细节"]),
            ("kenney_nature-kit.zip", "statue_block", "statue-block", "基座展项",
             "方形基座展项，可放置说明牌或作为对照样本。",
             ["statue", "base", "基座", "博物馆", "展台", "样本"]),
            ("kenney_furniture-kit.zip", "bench", "bench", "展厅长椅",
             "展厅中的休息长椅，用于组织观察点与动线。",
             ["bench", "长椅", "博物馆", "动线", "休息", "观察"]),
            ("kenney_fantasy-town-kit.zip", "wall-arch", "gallery-arch", "展厅拱门",
             "连接两个展厅的拱门，适合做区域分隔与路线引导。",
             ["arch", "拱门", "博物馆", "分区", "路线", "展厅"]),
            ("kenney_fantasy-town-kit.zip", "lantern", "gallery-lantern", "展厅吊灯",
             "悬挂的展厅灯，用于营造展陈光线与焦点。",
             ["lantern", "灯", "博物馆", "展陈", "光线", "焦点"]),
        ],
    },
    {
        "grammar": "studio",
        "title": "演播工位",
        "backdrop": ("studio-stage-backdrop.jpg", "演播工位概念图",
                      "演播/创作工位的整体基调参考：大屏、导播台、补光灯与冷色舞台光。"),
        "models": [
            ("kenney_factory-kit.zip", "screen-hanging-wide", "studio-screen-hanging", "演播大屏",
             "悬挂在演播区上方的大屏，用于展示脚本、画面或反馈。",
             ["screen", "大屏", "演播", "脚本", "画面", "反馈"]),
            ("kenney_factory-kit.zip", "screen-panel-wide", "studio-screen-panel", "拼接侧屏",
             "可拼接的侧屏，适合做多栏信息与分镜对照。",
             ["screen", "侧屏", "演播", "分镜", "对照", "多栏"]),
            ("kenney_factory-kit.zip", "screen-panel-flat", "studio-monitor-flat", "平面监视屏",
             "平面监视屏，用于显示参数、录制状态或提示。",
             ["screen", "监视屏", "演播", "录制", "参数", "提示"]),
            ("kenney_furniture-kit.zip", "speaker", "studio-speaker", "监听音箱",
             "演播工位旁的监听音箱，可承载声音、节奏与信号任务。",
             ["speaker", "音箱", "演播", "声音", "信号", "监听"]),
            ("kenney_furniture-kit.zip", "desk", "studio-desk", "导播工作台",
             "导播与剪辑的工作台，承载主要操作。",
             ["desk", "工作台", "演播", "导播", "剪辑", "操作"]),
            ("kenney_furniture-kit.zip", "chair", "studio-chair", "工作椅",
             "与工作台配套的椅子，用于标记操作位。",
             ["chair", "椅", "演播", "工位", "操作位"]),
            ("kenney_furniture-kit.zip", "lampSquareFloor", "studio-floor-lamp", "补光落地灯",
             "可移动补光灯，适合做光线、角度与画面效果任务。",
             ["lamp", "补光灯", "演播", "光线", "角度", "画面"]),
            ("kenney_furniture-kit.zip", "radio", "studio-radio", "调音收音机",
             "桌面调音/收音设备，用于声音参数与信号切换。",
             ["radio", "调音", "收音", "演播", "声音", "信号"]),
        ],
    },
    {
        "grammar": "training-ground",
        "title": "训练场",
        "backdrop": ("training-ground-backdrop.jpg", "训练场概念图",
                      "训练场的整体基调参考：草皮平台、移动踏板、障碍桶与清晨户外光。"),
        "models": [
            ("kenney_platformer-kit.zip", "block-grass-large", "block-grass-large", "草皮训练台",
             "大块草皮平台，作为训练场的主站台。",
             ["block", "grass", "训练台", "训练场", "平台", "主站台"]),
            ("kenney_platformer-kit.zip", "block-grass-low-large", "block-grass-low", "低矮训练台",
             "低矮平台，用于分层路线与起跳点。",
             ["block", "grass", "低台", "训练场", "路线", "起跳"]),
            ("kenney_platformer-kit.zip", "block-grass-corner", "block-grass-corner", "转角训练台",
             "转角平台，适合做路线转向与空间判断。",
             ["block", "corner", "转角", "训练场", "路线", "空间"]),
            ("kenney_platformer-kit.zip", "block-moving-blue", "block-moving-blue", "蓝色移动踏板",
             "会移动的蓝色踏板，承载节奏、时机与顺序任务。",
             ["block", "moving", "移动踏板", "训练场", "时机", "节奏"]),
            ("kenney_platformer-kit.zip", "block-moving-large", "block-moving-large", "大型移动台",
             "大型移动平台，适合做条件变化与预测。",
             ["block", "moving", "移动台", "训练场", "条件", "预测"]),
            ("kenney_platformer-kit.zip", "barrel", "barrel", "障碍桶",
             "训练场上的障碍物，用于标记检查点或限制路线。",
             ["barrel", "障碍", "训练场", "检查点", "路线"]),
            ("kenney_platformer-kit.zip", "arrows", "arrows", "方向指示牌",
             "指示训练方向的路标，用于组织路线和提示。",
             ["arrow", "指示", "训练场", "方向", "路线", "提示"]),
        ],
    },
    {
        "grammar": "job-site",
        "title": "施工现场",
        "backdrop": ("job-site-backdrop.jpg", "施工现场概念图",
                      "施工现场的整体基调参考：结构柱、半幅楼板、围挡与塔吊剪影。"),
        "models": [
            ("kenney_building-kit.zip", "barricade-doorway-a", "barricade-doorway", "施工门洞围挡",
             "未完工门洞的围挡，标记施工边界与安全区。",
             ["barricade", "围挡", "施工现场", "边界", "安全", "门洞"]),
            ("kenney_building-kit.zip", "column-wide", "column-wide", "结构立柱",
             "宽截面结构柱，适合做承重、顺序与结构关系任务。",
             ["column", "立柱", "施工现场", "承重", "结构", "顺序"]),
            ("kenney_building-kit.zip", "floor-half", "floor-half", "半幅楼板",
             "半幅楼板，表现未完成楼层与施工进度。",
             ["floor", "楼板", "施工现场", "进度", "楼层"]),
            ("kenney_building-kit.zip", "stairs-open", "stairs-open", "开放楼梯",
             "无护栏的开放楼梯，适合做工序与安全边界判断。",
             ["stairs", "楼梯", "施工现场", "工序", "安全", "边界"]),
            ("kenney_building-kit.zip", "plating-detailed", "plating-detailed", "花纹钢格板",
             "带细节的钢格板，作为可铺设的楼面材料。",
             ["plating", "钢格板", "施工现场", "材料", "铺设"]),
            ("kenney_building-kit.zip", "gutter-vertical", "gutter-vertical", "竖向落水管",
             "竖向排水管，适合做管线顺序与接口匹配。",
             ["gutter", "落水管", "施工现场", "管线", "接口", "顺序"]),
            ("kenney_building-kit.zip", "wall-half", "wall-half", "半高墙",
             "半高墙体，表现隔断与未完成砌筑。",
             ["wall", "半高墙", "施工现场", "隔断", "砌筑"]),
            ("kenney_building-kit.zip", "roof-flat-center", "roof-flat-center", "平屋顶中心件",
             "平屋顶中心模块，用于封顶工序与完工检查。",
             ["roof", "屋顶", "施工现场", "封顶", "完工", "检查"]),
        ],
    },
    {
        "grammar": "debate-hall",
        "title": "议事厅",
        "backdrop": ("debate-hall-backdrop.jpg", "议事厅概念图",
                      "议事厅的整体基调参考：石拱门、立柱、长桌与高窗侧光。"),
        "models": [
            ("kenney_castle-kit.zip", "tower-square-mid-door", "hall-gate", "议事厅拱门",
             "带门洞的塔楼中段，作为议事厅入口。",
             ["gate", "拱门", "议事厅", "入口", "门洞"]),
            ("kenney_castle-kit.zip", "wall-pillar", "hall-pillar", "厅内壁柱",
             "带柱式的墙面，适合做立场、阵营与空间分区。",
             ["pillar", "壁柱", "议事厅", "阵营", "分区"]),
            ("kenney_castle-kit.zip", "flag-banner-long", "hall-banner", "长条立幡",
             "悬挂的长条旗帜，用于标记议题或阵营。",
             ["banner", "立幡", "议事厅", "议题", "阵营", "标记"]),
            ("kenney_castle-kit.zip", "stairs-stone-square", "hall-stairs", "石阶讲台",
             "方形石阶，可作为发言台或分层座位。",
             ["stairs", "讲台", "议事厅", "发言", "座位"]),
            ("kenney_castle-kit.zip", "wall-doorway", "hall-side-door", "侧门门洞",
             "议事厅侧门，适合做进出场与旁听路线。",
             ["door", "侧门", "议事厅", "进出场", "旁听", "路线"]),
            ("kenney_furniture-kit.zip", "bench", "hall-bench", "旁听长椅",
             "旁听席长椅，用于安排听众与发言顺序。",
             ["bench", "长椅", "议事厅", "旁听", "发言", "顺序"]),
            ("kenney_furniture-kit.zip", "table", "hall-table", "议事长桌",
             "议事长桌，承载提案、证据与表决材料。",
             ["table", "长桌", "议事厅", "提案", "证据", "表决"]),
        ],
    },
    {
        "grammar": "observatory",
        "title": "天文台",
        "backdrop": ("observatory-dome-backdrop.jpg", "天文台概念图",
                      "天文台的整体基调参考：玻璃穹顶、射电天线、星图屏与深蓝夜空。"),
        "models": [
            ("kenney_space-kit.zip", "satelliteDish_large", "satellite-dish-large", "射电天线",
             "大型射电天线，适合做信号接收与角度调整任务。",
             ["satellite", "dish", "天线", "天文台", "信号", "角度"]),
            ("kenney_space-kit.zip", "hangar_roundA", "observatory-dome", "玻璃观测穹顶",
             "带玻璃穹顶的观测建筑，作为天文台主体。",
             ["dome", "穹顶", "天文台", "观测", "建筑", "玻璃"]),
            ("kenney_space-kit.zip", "desk_computer", "observatory-desk", "星图工作台",
             "带屏幕的工作台，用于记录观测数据与坐标。",
             ["desk", "工作台", "天文台", "星图", "数据", "坐标"]),
            ("kenney_space-station-kit.zip", "table-display-planet", "planet-display", "行星展示台",
             "展示行星模型的圆台，适合做轨道、尺度与分类任务。",
             ["planet", "行星", "天文台", "轨道", "尺度", "分类"]),
            ("kenney_space-station-kit.zip", "computer-screen", "observatory-screen", "天象屏",
             "宽幅天象屏，用于显示星图、光谱或观测结果。",
             ["screen", "天象屏", "天文台", "星图", "光谱", "观测"]),
            ("kenney_space-kit.zip", "rock_largeA", "observatory-rock", "观测岩台",
             "观测站基座的岩石，营造高地环境。",
             ["rock", "岩石", "天文台", "高地", "基座"]),
            ("kenney_nature-kit.zip", "tree_pineTallA", "observatory-pine", "山顶松",
             "山顶松树，作为观测站周边的自然参照。",
             ["tree", "松树", "天文台", "山顶", "自然"]),
        ],
    },
    {
        "grammar": "memory-palace",
        "title": "记忆宫殿",
        "backdrop": ("memory-palace-backdrop.jpg", "记忆宫殿概念图",
                      "记忆宫殿的整体基调参考：石坛、烛台、方尖柱与幽深回廊。"),
        "models": [
            ("kenney_graveyard-kit.zip", "altar-stone", "memory-altar", "记忆石坛",
             "石制祭坛式基座，作为记忆宫殿的中心锚点。",
             ["altar", "石坛", "记忆宫殿", "锚点", "基座"]),
            ("kenney_graveyard-kit.zip", "candle", "memory-candles", "记忆烛台",
             "单座烛台，用于标记记忆节点与顺序。",
             ["candle", "烛台", "记忆宫殿", "节点", "顺序"]),
            ("kenney_graveyard-kit.zip", "pillar-obelisk", "memory-obelisk", "记忆方尖柱",
             "高耸的方尖柱，适合做路径标记与空间定位。",
             ["obelisk", "方尖柱", "记忆宫殿", "路径", "定位"]),
            ("kenney_graveyard-kit.zip", "column-large", "memory-column", "宫殿石柱",
             "承重石柱，用于划分记忆区域。",
             ["column", "石柱", "记忆宫殿", "区域", "划分"]),
            ("kenney_graveyard-kit.zip", "lantern-candle", "memory-lantern", "烛光宫灯",
             "烛光灯笼，提供局部照明与焦点。",
             ["lantern", "宫灯", "记忆宫殿", "照明", "焦点"]),
            ("kenney_nature-kit.zip", "statue_head", "memory-bust", "记忆头像",
             "头像雕塑，作为具体的记忆挂点。",
             ["statue", "头像", "记忆宫殿", "挂点", "雕塑"]),
            ("kenney_furniture-kit.zip", "bench", "memory-bench", "回廊长椅",
             "回廊长椅，用于停顿、复述与提取练习。",
             ["bench", "长椅", "记忆宫殿", "复述", "提取"]),
        ],
    },
    {
        "grammar": "spiral-tower",
        "title": "螺旋塔",
        "backdrop": ("spiral-tower-backdrop.jpg", "螺旋塔概念图",
                      "螺旋塔的整体基调参考：六角塔身、旋转石阶、塔顶旗帜与薄雾。"),
        "models": [
            ("kenney_castle-kit.zip", "tower-hexagon-base", "tower-hexagon-base", "六角塔基",
             "六角形塔基，作为螺旋塔的起点。",
             ["tower", "塔基", "螺旋塔", "起点", "六角"]),
            ("kenney_castle-kit.zip", "tower-hexagon-mid", "tower-hexagon-mid", "六角塔身",
             "六角塔身，用于逐层加高与路线盘旋。",
             ["tower", "塔身", "螺旋塔", "逐层", "盘旋"]),
            ("kenney_castle-kit.zip", "tower-hexagon-roof", "tower-hexagon-roof", "六角塔顶",
             "六角塔顶，标记螺旋塔的终点。",
             ["tower", "塔顶", "螺旋塔", "终点", "六角"]),
            ("kenney_castle-kit.zip", "tower-square-mid-windows", "tower-windows", "带窗塔身",
             "带窗塔身，适合做层级观察与内外对照。",
             ["tower", "窗", "螺旋塔", "层级", "观察", "对照"]),
            ("kenney_castle-kit.zip", "stairs-stone", "spiral-stairs", "石阶通道",
             "连接塔层的石阶，承载逐层上升的路线。",
             ["stairs", "旋转", "螺旋塔", "上升", "路线"]),
            ("kenney_castle-kit.zip", "flag-pennant", "tower-pennant", "塔顶三角旗",
             "塔顶小旗，用于标记到达与成就。",
             ["flag", "旗", "螺旋塔", "到达", "成就"]),
            ("kenney_castle-kit.zip", "tower-square-top-roof", "tower-square-roof", "方塔屋顶",
             "方形塔顶，作为另一条支线的终点。",
             ["tower", "屋顶", "螺旋塔", "支线", "终点"]),
        ],
    },
    {
        "grammar": "bazaar",
        "title": "集市",
        "backdrop": ("bazaar-night-backdrop.jpg", "集市夜景概念图",
                      "集市场景的整体基调参考：彩色摊位、货车、喷泉与夜市灯笼。"),
        "models": [
            ("kenney_fantasy-town-kit.zip", "stall-red", "stall-red", "红棚摊位",
             "红色遮阳棚摊位，作为集市的交易点。",
             ["stall", "摊位", "集市", "交易", "红棚"]),
            ("kenney_fantasy-town-kit.zip", "stall-green", "stall-green", "绿棚摊位",
             "绿色遮阳棚摊位，适合做对照与分类。",
             ["stall", "摊位", "集市", "对照", "分类", "绿棚"]),
            ("kenney_fantasy-town-kit.zip", "stall-bench", "stall-bench", "摊位长凳",
             "摊位前的长凳，用于排队、议价与等待。",
             ["bench", "长凳", "集市", "排队", "议价"]),
            ("kenney_fantasy-town-kit.zip", "cart-high", "market-cart", "高栏板货车",
             "带高栏板的运货马车，表现货物进出与路线。",
             ["cart", "货车", "集市", "货物", "路线"]),
            ("kenney_fantasy-town-kit.zip", "fountain-center", "market-fountain", "集市喷泉",
             "集市中心的喷泉，作为空间锚点与汇合点。",
             ["fountain", "喷泉", "集市", "锚点", "汇合"]),
            ("kenney_fantasy-town-kit.zip", "lantern", "market-lantern", "集市挂灯",
             "悬挂的集市灯，用于营造夜市与焦点。",
             ["lantern", "挂灯", "集市", "夜市", "焦点"]),
            ("kenney_fantasy-town-kit.zip", "banner-red", "market-banner", "集市红幡",
             "红色长幡，用于标记摊位区域与活动。",
             ["banner", "红幡", "集市", "区域", "活动"]),
        ],
    },
    {
        "grammar": "theater",
        "title": "剧场",
        "backdrop": ("theater-stage-backdrop.jpg", "剧场舞台概念图",
                      "剧场场景的整体基调参考：舞台拱、红幕、木台阶与观众长椅。"),
        "models": [
            ("kenney_fantasy-town-kit.zip", "wall-arch-top", "stage-arch", "舞台拱",
             "舞台前的拱形结构，作为演出的画框。",
             ["arch", "舞台拱", "剧场", "演出", "画框"]),
            ("kenney_fantasy-town-kit.zip", "banner-red", "stage-curtain", "舞台红幕",
             "红色长幕/横幅，用于标记舞台前后区。",
             ["banner", "红幕", "剧场", "前后区", "舞台"]),
            ("kenney_fantasy-town-kit.zip", "stairs-wide-wood", "stage-stairs", "宽木台阶",
             "通往舞台的宽木台阶，承载上下场路线。",
             ["stairs", "木台阶", "剧场", "上下场", "路线"]),
            ("kenney_fantasy-town-kit.zip", "lantern", "stage-lantern", "舞台脚灯",
             "舞台边的灯，用于照明与氛围。",
             ["lantern", "脚灯", "剧场", "照明", "氛围"]),
            ("kenney_furniture-kit.zip", "bench", "theater-bench", "观众长椅",
             "观众席长椅，用于安排观看位置。",
             ["bench", "长椅", "剧场", "观众席", "观看"]),
            ("kenney_fantasy-town-kit.zip", "pillar-stone", "stage-pillar", "剧场石柱",
             "舞台侧面的石柱，用于支撑拱门与分区。",
             ["pillar", "石柱", "剧场", "拱门", "分区"]),
            ("kenney_nature-kit.zip", "statue_column", "theater-statue", "剧场雕像",
             "柱式雕像，作为剧场入口的装饰与地标。",
             ["statue", "雕像", "剧场", "入口", "地标"]),
        ],
    },
    {
        "grammar": "archipelago",
        "title": "群岛",
        "backdrop": ("archipelago-dawn-backdrop.jpg", "群岛黎明概念图",
                      "群岛场景的整体基调参考：棕榈、礁岩、木栈桥与停泊帆船。"),
        "models": [
            ("kenney_nature-kit.zip", "tree_palmTall", "palm-tall", "高棕榈",
             "海岛上的高棕榈，作为地标与遮荫。",
             ["palm", "棕榈", "群岛", "地标", "遮荫"]),
            ("kenney_nature-kit.zip", "tree_palmBend", "palm-bend", "弯棕榈",
             "弯曲的棕榈，用于表现风向与海岸线。",
             ["palm", "棕榈", "群岛", "风向", "海岸"]),
            ("kenney_nature-kit.zip", "cliff_large_rock", "island-cliff", "海岛礁岩",
             "海岛边缘的礁岩柱，用作地标与岛屿边界。",
             ["cliff", "礁岩", "群岛", "岛屿", "边缘"]),
            ("kenney_nature-kit.zip", "bridge_wood", "wood-bridge", "木栈桥",
             "连接两块陆地的木桥，承载跨岛路线。",
             ["bridge", "木桥", "群岛", "跨岛", "路线"]),
            ("kenney_nature-kit.zip", "canoe", "canoe", "独木舟",
             "可划行的独木舟，表现水上移动与载具。",
             ["canoe", "独木舟", "群岛", "水上", "载具"]),
            ("kenney_pirate-kit.zip", "ship-medium", "sailboat", "中型帆船",
             "停泊的中型帆船，作为港口与远航目标。",
             ["ship", "帆船", "群岛", "港口", "远航"]),
            ("kenney_pirate-kit.zip", "structure-platform-dock", "dock-platform", "木码头",
             "伸入水面的木码头，作为登船与卸货点。",
             ["dock", "码头", "群岛", "登船", "卸货"]),
            ("kenney_pirate-kit.zip", "barrel", "cargo-barrel", "船货木桶",
             "码头上的木桶，作为货物、补给与证据载体。",
             ["barrel", "木桶", "群岛", "货物", "补给"]),
        ],
    },
]


def find_glb(zf: zipfile.ZipFile, model: str) -> str:
    candidates = [
        n for n in zf.namelist()
        if n.lower().endswith(f"/{model.lower()}.glb")
    ]
    if not candidates:
        raise FileNotFoundError(f"zip 中找不到模型 {model}.glb")
    # Prefer the GLB format folder, then GLTF format.
    for key in ("/glb format/", "/gltf format/"):
        for name in candidates:
            if key in name.lower():
                return name
    return candidates[0]


def find_preview(zf: zipfile.ZipFile, model: str) -> str | None:
    names = zf.namelist()
    for candidate in (
        f"Previews/{model}.png",
        f"Isometric/{model}_NE.png",
        f"Isometric/{model}_SW.png",
        f"Side/{model}.png",
        f"Renders/{model}.png",
    ):
        if candidate in names:
            return candidate
    # Some packs keep previews under a subfolder.
    suffix = f"/{model}.png"
    for name in names:
        if name.lower().endswith(suffix.lower()) and "/previews/" in name.lower():
            return name
    suffix = f"/{model}_NE.png"
    for name in names:
        if name.lower().endswith(suffix.lower()):
            return name
    return None


def glb_texture_uri(path: Path) -> str | None:
    data = path.read_bytes()
    if data[:4] != b"glTF":
        raise ValueError(f"不是合法 GLB：{path}")
    _, _, length = struct.unpack("<III", data[:12])
    if length != len(data):
        raise ValueError(f"GLB 长度字段不一致：{path}")
    offset = 12
    chunk_len, chunk_type = struct.unpack("<II", data[offset:offset + 8])
    if chunk_type != 0x4E4F534A:  # JSON
        raise ValueError(f"GLB 首块不是 JSON：{path}")
    doc = json.loads(data[offset + 8:offset + 8 + chunk_len])
    uris = [image.get("uri") for image in doc.get("images", []) if image.get("uri")]
    return uris[0] if uris else None


def build(check_only: bool = False) -> list[dict]:
    if not PACK_DIR.exists():
        sys.exit(f"资源包目录不存在：{PACK_DIR}")
    entries: list[dict] = []
    errors: list[str] = []
    for kit in KITS:
        grammar = kit["grammar"]
        dest_dir = MODEL_DIR / f"kenney-{grammar}"
        texture_sources: set[str] = set()
        for source_zip, model, dest, label, purpose, keywords in kit["models"]:
            zip_path = PACK_DIR / source_zip
            if not zip_path.exists():
                errors.append(f"{grammar}: 缺少资源包 {source_zip}")
                continue
            with zipfile.ZipFile(zip_path) as zf:
                try:
                    glb_name = find_glb(zf, model)
                except FileNotFoundError as exc:
                    errors.append(f"{grammar}: {exc}")
                    continue
                preview_name = find_preview(zf, model)
                if check_only:
                    print(f"OK  {grammar:16s} {model:28s} -> {dest:24s}  preview={preview_name}")
                    continue
                dest_dir.mkdir(parents=True, exist_ok=True)
                target = dest_dir / f"{dest}.glb"
                target.write_bytes(zf.read(glb_name))
                uri = glb_texture_uri(target)
                if uri:
                    if uri != "Textures/colormap.png":
                        errors.append(f"{grammar}/{dest}: 未预期的贴图引用 {uri}")
                    else:
                        texture_sources.add(source_zip)
                entries.append({
                    "id": f"model.{grammar}-{dest}",
                    "kind": "model",
                    "label": label,
                    "purpose": purpose,
                    "tags": [grammar, *keywords, f"kit.{grammar}"],
                    "src": f"/game/assets/models/kenney-{grammar}/{dest}.glb",
                    "previewSrc": f"/game/assets/images/preview-{grammar}-{dest}.png",
                    "source": f"https://kenney.nl/assets/{Path(source_zip).stem.replace('kenney_', '')}",
                    "license": "CC0-1.0",
                    "author": "Kenney",
                })
        if check_only:
            continue
        if len(texture_sources) > 1:
            errors.append(f"{grammar}: 同一 kit 混用了多套贴图 {sorted(texture_sources)}")
        if texture_sources:
            source_zip = next(iter(texture_sources))
            with zipfile.ZipFile(PACK_DIR / source_zip) as zf:
                texture_name = next(
                    (n for n in zf.namelist()
                     if n.lower().endswith("/textures/colormap.png") and "glb format" in n.lower()),
                    next((n for n in zf.namelist() if n.lower().endswith("/textures/colormap.png")), None),
                )
                if not texture_name:
                    errors.append(f"{grammar}: {source_zip} 找不到 colormap.png")
                else:
                    texture_target = dest_dir / "Textures" / "colormap.png"
                    texture_target.parent.mkdir(parents=True, exist_ok=True)
                    texture_target.write_bytes(zf.read(texture_name))
        backdrop_file = kit["backdrop"][0]
        backdrop_label = f"{kit['title']}素材总览图"
        backdrop_purpose = f"{kit['title']} kit 的模型总览，用于素材库预览与搭景参考。"
        entries.append({
            "id": f"image.{grammar}-backdrop",
            "kind": "image",
            "label": backdrop_label,
            "purpose": backdrop_purpose,
            "tags": [grammar, "background", "backdrop", "overview", "总览", "场景", f"kit.{grammar}"],
            "src": f"/game/assets/images/{backdrop_file}",
            "source": "Rendered with Three.js from the kit's CC0 models for this project",
            "license": "Project-internal",
            "author": "World Design Studio (AI generated)",
        })
    if errors:
        print("发现错误：", file=sys.stderr)
        for error in errors:
            print(" -", error, file=sys.stderr)
        sys.exit(1)
    return entries


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="只校验资源包与模型名，不写文件")
    parser.add_argument("--output", default=str(ROOT / "content/asset-kits.generated.json"))
    args = parser.parse_args()
    entries = build(check_only=args.check)
    if args.check:
        print(f"\n共 {len(KITS)} 个 kit，模型名全部可解析。")
        return
    Path(args.output).write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已生成 {len(entries)} 条素材记录 -> {args.output}")


if __name__ == "__main__":
    main()
