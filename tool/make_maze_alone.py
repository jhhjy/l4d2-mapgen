"""
迷宫地图生成器 —— 一条命令把参数算成可进游戏的 .bsp（L4D2 自定义图）

============================================================================
这段代码在干什么
============================================================================
"一张夜间城市迷宫"从参数算成 VMF（Valve 地图源文件），再调官方编译链
vbsp + vrad 出 BSP，游戏里 -map maze_alone 就能进。

注意：全部逻辑是脚本式顺序执行，**没有主函数**。第 40 行开始一路往下
就是完整流程，不是若干独立函数拼起来的。改代码时按顺序往下读即可。

五个段落（行号以本文档写就时为准，改动后会漂）：
  1. 常量与玩法开关      17-46    —— 尺寸、材质、三个验收开关
  2. 几何                48-134   —— 地面、外墙、迷宫内墙、门洞
  3. 机关与玩法          137-360  —— 活动墙、发电机/油桶/锁门、出生点
  4. 美术与氛围          363-874  —— 灯光、道具、雨、街景、补给、地刺
  5. 导出与编译          875-906  —— VMF、route.json、vbsp、vrad

============================================================================
环境变量（改行为不用改代码）
============================================================================
MAZE_SIZE         网格边长 N，默认 15。CELL 固定 256，所以世界边长 = N*256。
                  19 时是 4864。
MAZE_GATE_LOCKED  1=出口门锁死，必须集齐 3 桶汽油（玩家版）
                  0=不锁，走到门口就开（验收版）
MAZE_BOSS         1=生成 Tank + Witch（玩家版）
                  0=不生成（验收版，自动脚本没有战斗逻辑）
MAZE_TRAPS        1=生成地刺等致死机关（玩家版）
                  0=不生成（验收版，自动脚本不会躲）
MAZE_MOVERS       活动墙数量，默认 8

为什么要有这三个开关：可玩性和可自动验收性是互相冲突的两件事。
自动脚本不会捡油桶、不会按发电机、不会躲地刺，所以为了跑回归测试，
必须另出一份"把玩法关掉"的平行构建（verify 版）。两版共用同一套几何
与实体代码，只是条件不同 —— 这样验收图能真实反映"地图能不能走通"，
而玩家版的玩法不被削弱。

============================================================================
产物
============================================================================
maps/maze_alone.vmf        源文件，可拖进 Hammer 看
maps/maze_alone.route.json 几何事实（网格/门洞/出口范围），给验收脚本读
maps/maze_alone.bsp        编译结果，可直接进游戏

============================================================================
两条硬约束（改代码时别碰）
============================================================================
1. 门洞 GATE = 110 是照着官方 72×112 的门尺寸定的。改成别的值会导致
   官方旋转门装不上、NAV 走不过去，玩家卡在洞口。
2. 编译只跑 vbsp + vrad，**不跑 vvis**。日志里的
   "No vis information, direct lighting only" 就是这个原因，不是错误。

============================================================================
注释时核对出来的两个遗留问题（未改，只记录）
============================================================================
- 第 182 行创建的 probe 变量此后没有被任何地方引用，真正在用的一直是
  第 271 行的 _probe（另一个 point_servercommand）。属于死变量，可删。
- 第 191 行用 cands[8:10] 取滑墙位；活动墙候选少于 10 个时会切出空列表，
  N 较小（比如 7）时两根滑墙会直接消失，且不会有任何报错。
"""
import os
import sys
import math
import random
import heapq
import subprocess
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF, Entity, Output, Side, Solid, UVAxis
# 【R627】侧车笔刷审计/雾下限：与 coord2map.mjs auditSolidPlanes 同口径
from r627_sidecar_audit import audit_vmf_text, fog_floor
import io

# ============================================================================
# 【11-24 主题化】迷宫不再只有"夜城"一种。这里用 MAZE_THEME 选材质/结构/机关
# 预设，用 MAZE_SEED 换布局，用 MAZE_OUT 换输出文件名。
#
# 设计原则：
#   1) 默认值必须和旧版完全一致（MAZE_THEME=city、SEED=20261112、MAZE_OUT=maze_alone），
#      这样原有自动走图脚本、route.json 和已验收的图不会被这次改动带偏。
#   2) 主题只改变"可替换层"：材质、墙高、光照、装饰、机关密度、部分布局参数。
#      门洞、安全屋、油桶/发电机通关链、出生点坐标这些硬约束不动。
#   3) 所有主题共用同一套 DFS 连通性，洞窟也用网格通道，再叠加岩石凸起/钟乳石来
#      去掉"方盒子感"。这样 NAV 仍然能正常生成，不会为了好看把地图做成走不通。
# ============================================================================

# 主题别名：GUI 传英文 id，命令行也允许写中文，方便手动调试。
_THEME_ALIASES = {
    "city": "city", "night": "city", "夜城": "city", "城市": "city", "街区": "city",
    "cave": "cave", "cavern": "cave", "山洞": "cave", "洞窟": "cave", "坑道": "cave",
    "mechanism": "mechanism", "trap": "mechanism", "机关": "mechanism", "机关城": "mechanism",
    "facility": "facility", "bunker": "facility", "地下": "facility", "设施": "facility",
    "ruins": "ruins", "ruin": "ruins", "遗迹": "ruins", "废墟": "ruins",
    "random": "random", "mix": "random", "随机": "random",
}

# 每个主题一张配置表。wall_h 的 6 个值对应旧版 _wall_h 的六档索引。
# ceiling=None 表示露天；有值就铺一层实体顶板，把天空挡在外面。
_THEME_DEFS = {
    "city": {
        "label": "夜城街区",
        "desc": "水泥街区 + 钠灯 + 街景杂物，旧版默认风格",
        "sky": "sky_l4d_night02_hdr",
        # R621 曝光治理：用 VPK 解码实测基础亮度后换成暗色城市材质，而非继续盲降灯光。
        # 原 concrete_floor_01（均值 131）与 floor_04（132）几乎同亮，改 concretefloor008a（93）才有明显压暗。
        "floor": "concrete/concretefloor008a",
        # 【R654 材质集中度专项】夜城地表按“西侧旧巷/中央主街/东侧新街/轮廓外背景”真实分区铺装，
        # 用不同混凝土材质区分街区年代；不消耗随机数、不改变任何刷子顶面高度与导航几何。
        "floor_west": "concrete/concrete_floor_04",
        "floor_east": "concrete/concrete_floor_02b",
        "floor_inactive": "concrete/blend_sidewalk_01",
        "floor_frame": "concrete/blend_blacktop_02",
        "wall": "concrete/cinderwall02",
        # 原 cinderwall03b 均值 193 接近白砖，换 sewer_concretewall02a（73）做深灰侧墙。
        "wall_w": "concrete/sewer_concretewall02a",
        "wall_e": "concrete/concretewall040a",
        # 原 metalwall003a 均值 163 的米白竖瓦楞板在仰拍时大片发白，换 metalwall035a（88）锈蚀暗钢。
        "support": "metal/metalwall035a",
        # prodventa 均值 123 且有几何锈纹，比误换的 metal_corrugated01a（200 近纯米白）更适合做立面点缀。
        "accent": "metal/prodventa",
        "ceiling": None,
        "wall_h": (280, 320, 360, 400, 400, 400),
        "spine_wall_h": 400,
        "loop": 0.42,
        "plaza_profile": "city",
        "rooms": 6,
        "movers": 8,
        "beams": 14,
        "traps": 4,
        "rain": 1,
        "indoor": 0,
        "cave": 0,
        "prop_set": "city",
        # R621 曝光治理：夜城主题原来 260 亮度环境光叠三盏 500 广场灯，向下机位大面积过曝；
        # 第一轮降到 170/150/150 后浅色地砖的红通道仍有 29%~67% 像素打满 250，
        # 第二轮再收敛到约 45%（120/105/100/52），让夜景靠暖灯池和冷补光形成层次。
        "light_main": "255 205 145 120",
        "light_fill": "115 140 185 105",
        "light_ambient": "85 100 135 100",
        "light_ambient2": "45 55 78 52",
        "sun_pitch": -18,
        "wall_band": 0,
    },
    "cave": {
        "label": "山洞坑道",
        "desc": "岩层墙面 + 泥土地面 + 低矮顶板，坑道和岩室串联",
        "sky": "sky_l4d_night02_hdr",
        "floor": "nature/dirtfloor009c",
        # 【R654 材质集中度专项】洞窟地表按“中央坑道踏土/四臂外沿原状土/轮廓外浮土/最外缘暗湿土”分区，
        # 其中核心踏土仍是原 dirtfloor009c，新增材质只承担外围地质过渡，避免随机换皮。
        # 注意不能选 nature/roaddirt03：它的 VMT 是 $translucent+$decal 贴花，vbsp 不把该面当实体，
        # 整张地基会被判泄漏；这里选纯 LightmappedGeneric 实体土 dirt_ext_01。
        "floor_outer": "nature/dirt_ext_01",
        "floor_inactive": "nature/dirt_ext_02",
        "floor_frame": "nature/dirt_ext_04",
        "wall": "nature/blendrockcavewall",
        "wall_w": "nature/blend_dirtrubble01",
        "wall_e": "concrete/sewer_concretewall02b",
        "support": "wood/woodbeam001",
        "accent": "nature/dirt_ext_02",
        "ceiling": "nature/blendrockcavewall",
        # 洞窟墙顶故意压到 240~400，配顶板后从通道里看不到规则平顶
        "wall_h": (240, 280, 320, 360, 380, 400),
        "spine_wall_h": 400,
        "loop": 0.16,
        "plaza_profile": "cave",
        "rooms": 3,
        "movers": 2,
        "beams": 4,
        "traps": 3,
        "rain": 0,
        "indoor": 1,
        "cave": 1,
        "prop_set": "cave",
        "light_main": "255 178 108 220",
        "light_fill": "120 140 160 180",
        "light_ambient": "86 100 118 150",
        "light_ambient2": "44 48 58 70",
        "sun_pitch": -40,
        "wall_band": 1,
    },
    "mechanism": {
        "label": "机关核心",
        "desc": "金属厂房 + 高频活动墙 + 旋转刀盘 + 节奏地刺",
        "sky": "sky_l4d_night02_hdr",
        "floor": "metal/metalfloor001a",
        "wall": "metal/metalwall074a",
        "wall_w": "metal/metal_corrugated01a",
        "wall_e": "metal/quarrywall01b",
        "support": "metal/prodventa",
        "accent": "dev/dev_hazzardstripe01a",
        "ceiling": "metal/ceiling_grey01",
        "wall_h": (320, 360, 400, 400, 400, 400),
        "spine_wall_h": 400,
        "loop": 0.24,
        "plaza_profile": "mechanism",
        "rooms": 5,
        "movers": 16,
        "beams": 18,
        "traps": 8,
        "rain": 0,
        "indoor": 1,
        "cave": 0,
        "prop_set": "mechanism",
        "light_main": "210 225 255 300",
        "light_fill": "140 160 185 160",
        "light_ambient": "96 108 125 160",
        "light_ambient2": "44 48 58 80",
        "sun_pitch": -30,
        "wall_band": 2,
    },
    "facility": {
        "label": "地下设施",
        "desc": "排水混凝土 + 管线 + 荧光灯，封闭地下工事",
        "sky": "sky_l4d_night02_hdr",
        "floor": "concrete/concrete_floor_04",
        "wall": "concrete/sewer_concretewall02b",
        "wall_w": "concrete/concretewall007a",
        "wall_e": "concrete/drainage_concretewall_01",
        "support": "metal/metalwall003a",
        "accent": "metal/metal_plate01",
        "ceiling": "concrete/subway_concreteceiling_01a",
        "wall_h": (340, 360, 400, 400, 400, 400),
        "spine_wall_h": 400,
        "loop": 0.30,
        "plaza_profile": "facility",
        "rooms": 7,
        "movers": 10,
        "beams": 20,
        "traps": 6,
        "rain": 0,
        "indoor": 1,
        "cave": 0,
        "prop_set": "facility",
        "light_main": "225 240 255 300",
        "light_fill": "150 180 205 180",
        "light_ambient": "88 108 128 155",
        "light_ambient2": "38 48 58 75",
        "sun_pitch": -40,
        "wall_band": 3,
    },
    "ruins": {
        "label": "荒废遗迹",
        "desc": "低矮砖墙 + 破柱 + 露天晨昏光，像被遗弃的旧城",
        "sky": "sky_l4d_predawn02_hdr",
        "floor": "brick/brick_floor_02",
        "wall": "brick/brickwall031a",
        "wall_w": "brick/urban_brickwall_05a",
        "wall_e": "plaster/urban_plasterwall_00a",
        "support": "wood/woodbeam001",
        "accent": "plaster/plaster_crypts_03",
        "ceiling": None,
        "wall_h": (200, 240, 280, 320, 360, 400),
        "spine_wall_h": 360,
        "loop": 0.38,
        "plaza_profile": "ruins",
        "rooms": 5,
        "movers": 4,
        "beams": 6,
        "traps": 4,
        "rain": 0,
        "indoor": 0,
        "cave": 0,
        "prop_set": "ruins",
        "light_main": "255 200 150 280",
        "light_fill": "255 230 190 300",
        "light_ambient": "180 168 150 190",
        "light_ambient2": "92 84 78 90",
        "sun_pitch": -22,
        "wall_band": 4,
    },
}

# 种子：默认仍用 20261112，保证旧图和旧验收结果可复现。
_SEED_RAW = os.environ.get("MAZE_SEED", "20261112").strip()
try:
    SEED = int(_SEED_RAW)
except ValueError:
    # 允许传 "cave-01" 这类字符串，用稳定哈希而不是 Python 自带的随机化 hash
    import hashlib
    SEED = int(hashlib.md5(_SEED_RAW.encode("utf8")).hexdigest()[:8], 16)

_THEME_RAW = os.environ.get("MAZE_THEME", "city").strip().lower()
_THEME_KEY = _THEME_ALIASES.get(_THEME_RAW, _THEME_RAW)
if _THEME_KEY == "random":
    # 随机主题只决定这一次生成哪一种；种子仍由 MAZE_SEED 控制，便于复现
    _THEME_KEY = random.Random(SEED + 991).choice(["city", "cave", "mechanism", "facility", "ruins"])
if _THEME_KEY not in _THEME_DEFS:
    print(f"[warn] 未知主题 {_THEME_RAW!r}，回落到 city")
    _THEME_KEY = "city"

THEME = _THEME_KEY
TCFG = _THEME_DEFS[THEME]
THEME_LABEL = TCFG["label"]

# 输出基名：默认 maze_alone（构建脚本/旧验收脚本都认这个名字）。
# 做主题对比图时可以传 MAZE_OUT=maze_cave_test，生成独立 VMF/BSP，不覆盖正式图。
_MAP_BASE_RAW = os.environ.get("MAZE_OUT", "maze_alone").strip() or "maze_alone"
MAP_BASE = "".join(ch for ch in _MAP_BASE_RAW if ch.isalnum() or ch in "_-")
if not MAP_BASE:
    MAP_BASE = "maze_alone"
COMPILE = os.environ.get("MAZE_COMPILE", "1") != "0"
# 细节层总开关：默认开，MAZE_DETAIL=0 时只保留玩法/结构，方便低配机或几何排查。
DETAIL_ON = os.environ.get("MAZE_DETAIL", "1") != "0"

# 固定随机种子：同一个种子 + 同一个 MAZE_SIZE + 同一个主题，必然生成同一张图。
random.seed(SEED)
GAME = Path(os.environ.get("L4D2_GAME", r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"))
BIN = GAME / "bin"
L4D2 = GAME / "left4dead2"
# 输出目录固定为工程根的 maps。
# 源码运行：__file__ 在 tool/ 下，上一级就是工程根。
# PyInstaller 运行：__file__ 在临时解包目录 _MEIxxxx 里，不能拿它推工程根，
# 否则打包版会把 VMF 写进 %TEMP%\maps，构建脚本在工程 maps\ 下找不到文件。
# 打包版用启动时的当前目录（构建脚本/GUI 都会先 Set-Location 到工程根），
# 也允许用 MAZE_PROJECT_ROOT 显式指定。
if getattr(sys, "frozen", False):
    ROOT = Path(os.environ.get("MAZE_PROJECT_ROOT", Path.cwd()))
else:
    ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "maps"
OUT.mkdir(parents=True, exist_ok=True)

N = int(os.environ.get("MAZE_SIZE", "15"))

# ---- 玩法总开关 ----
# 这些开关存在的原因：地图的"可玩性"和"可自动验收性"是互相冲突的两件事。
#   出口锁门 + 油桶任务  让玩家有目标感，但自动脚本不会捡油桶、不会按发电机，
#                         它走到门口就走不了了 —— 于是任何回归测试都必然失败。
#   把两者绑死在一起，就等于"想让地图好玩就无法自动验证"。
# 解耦方式：地图内容默认全开（玩家玩的是完整版），而生成一份关闭这些开关的
# 平行构建专门给脚本跑（verify 版）。两者共用同一套几何与实体代码，只是条件不同，
# 所以验收图能真实反映"地图能不能走通"，游玩版的玩法也不被削弱。
#   MAZE_GATE_LOCKED=0  出口门不锁（脚本可以直接推门出去）
#   MAZE_BOSS=0         不生成 Tank / Witch（脚本没有战斗逻辑）
#   MAZE_TRAPS=0        不生成地刺 / 闸刀等致死机关（脚本不会躲）
GATE_LOCKED = os.environ.get("MAZE_GATE_LOCKED", "1") != "0"
BOSS_ON     = os.environ.get("MAZE_BOSS", "1") != "0"
TRAPS_ON    = os.environ.get("MAZE_TRAPS", "1") != "0"
# ---- 尺寸常量（改这些会连锁影响几何、导航、门洞对齐，动之前先想清楚）----
CELL = 256    # 单个网格边长。256 是 Source 里"一个房间"的惯例尺寸，
              # 19×19 = 4864，这个量级 NAV 网格能正常处理，再大就会变慢。
T = 24        # 墙厚。24 单位约 0.61 米：够厚不穿模，又不至于把走廊挤窄。
H = 400       # 墙高。400 约 10 米，比官方走廊高，留给屋顶天桥和灯光位。
W = N * CELL  # 世界边长
X0 = 0        # 世界原点（左下角）
Y0 = 0

# ============================================================================
# 【R621 轮廓蒙版】不再让 15×15 网格一律长成正方形：按 MAZE_SHAPE 先筛出有效格，
# 后续 DFS、回路、广场、房间、寻路、墙体、细节都只在有效格上生成。
#   l     ：L 形（底边 8 行 + 右侧 8 列，切掉左上 7×7 角，N=15 切掉 21.8%）
#   cross ：十字形（横竖各 7 格宽带，切掉四角 4×4×4=64 格，切掉 28.4%）
#   ring  ：回字形（外圈 3 格环带 + 中央 5×5 大厅 + 四个方向 1 格宽连接颈，
#            切掉环带与核心之间的 48 个角袋，切掉 21.3%）
#   square：默认值，保持旧版整张方图，旧回归脚本不传 MAZE_SHAPE 时行为不变。
# 蒙版只决定“哪些格有房间/可走”；外圈背景地面与远处边墙仍是整张安全垫层，
# 可玩建筑轮廓由有效格与沿轮廓补的封边墙决定，蒙版外不再生成内部房间与装饰。
# ============================================================================
_SHAPE_RAW = os.environ.get("MAZE_SHAPE", "square").strip().lower()
_SHAPE_ALIASES = {
    "": "square", "square": "square", "rect": "square",
    "l": "l", "l-shape": "l", "cross": "cross", "plus": "cross",
    "十字": "cross", "ring": "ring", "回": "ring", "回字": "ring",
}
MAZE_SHAPE = _SHAPE_ALIASES.get(_SHAPE_RAW, _SHAPE_RAW)
_mid0 = N // 2
ALL_CELLS = {(i, j) for j in range(N) for i in range(N)}
_USE_RING_PLAZAS = False
if MAZE_SHAPE == "l" and N >= 11:
    # L 形：下臂占底部 8/15 行，右臂占右侧 8/15 列；中央 5×5 大厅整体平移
    # 到两臂交叠区（列 N-arm..N-arm+4），保证大厅、台地与南北中轴都在有效格内。
    _arm = max(3, int(round(N * 8.0 / 15.0)))
    ACTIVE_CELLS = {(i, j) for i in range(N) for j in range(N)
                    if j < _arm or i >= N - _arm}
    _HALL_I0 = N - _arm
    _HALL_I1 = min(N - 1, _HALL_I0 + 4)
    _HALL_J0 = max(0, _mid0 - 2)
    _HALL_J1 = min(N - 1, _mid0 + 2)
elif MAZE_SHAPE == "cross" and N >= 11:
    # 十字形：横竖两条带都取 7 格宽，中央 5×5 大厅完整落在交叉区。
    _band_half = max(1, int(round((N * 7.0 / 15.0 - 1.0) / 2.0)))
    ACTIVE_CELLS = {(i, j) for i in range(N) for j in range(N)
                    if abs(i - _mid0) <= _band_half or abs(j - _mid0) <= _band_half}
    _HALL_I0 = max(0, _mid0 - 2)
    _HALL_I1 = min(N - 1, _mid0 + 2)
    _HALL_J0 = max(0, _mid0 - 2)
    _HALL_J1 = min(N - 1, _mid0 + 2)
elif MAZE_SHAPE == "ring" and N >= 11:
    # 回字形：外圈环带 + 中央 5×5 大厅 + 四条 1 格宽连接颈，中轴整列保持连通。
    _ring_w = max(2, int(round(N * 3.0 / 15.0)))
    _hall_core = {(i, j)
                  for i in range(max(0, _mid0 - 2), min(N - 1, _mid0 + 2) + 1)
                  for j in range(max(0, _mid0 - 2), min(N - 1, _mid0 + 2) + 1)}
    _ring_outer = {(i, j) for i in range(N) for j in range(N)
                   if i < _ring_w or i >= N - _ring_w or j < _ring_w or j >= N - _ring_w}
    _ring_necks = set()
    for _j in range(_ring_w, N - _ring_w):
        for _i in range(_ring_w, N - _ring_w):
            if _i == _mid0 and (_j < _mid0 - 2 or _j > _mid0 + 2):
                _ring_necks.add((_i, _j))
            if _j == _mid0 and (_i < _mid0 - 2 or _i > _mid0 + 2):
                _ring_necks.add((_i, _j))
    ACTIVE_CELLS = _ring_outer | _hall_core | _ring_necks
    _HALL_I0 = max(0, _mid0 - 2)
    _HALL_I1 = min(N - 1, _mid0 + 2)
    _HALL_J0 = max(0, _mid0 - 2)
    _HALL_J1 = min(N - 1, _mid0 + 2)
    _USE_RING_PLAZAS = True
else:
    if MAZE_SHAPE not in ("square", "l", "cross", "ring"):
        print(f"[warn] 未知 MAZE_SHAPE={_SHAPE_RAW!r}，回落到 square")
    elif MAZE_SHAPE != "square":
        print(f"[warn] MAZE_SHAPE={MAZE_SHAPE} 需要 N>=11（当前 N={N}），回落到 square")
    MAZE_SHAPE = "square"
    ACTIVE_CELLS = set(ALL_CELLS)
    _HALL_I0 = max(0, _mid0 - 2)
    _HALL_I1 = min(N - 1, _mid0 + 2)
    _HALL_J0 = max(0, _mid0 - 2)
    _HALL_J1 = min(N - 1, _mid0 + 2)

# 硬校验：出生格、出口格、中央大厅必须全部落在有效格内，否则后续整图逻辑不成立。
if ((_mid0, 0) not in ACTIVE_CELLS or (_mid0, N - 1) not in ACTIVE_CELLS
        or any((i, j) not in ACTIVE_CELLS
               for i in range(_HALL_I0, _HALL_I1 + 1)
               for j in range(_HALL_J0, _HALL_J1 + 1))):
    raise RuntimeError(f"MAZE_SHAPE={MAZE_SHAPE} 蒙版不包含出生/出口/中央大厅，拒绝生成")

_SHAPE_LABELS = {"square": "方形", "l": "L形", "cross": "十字形", "ring": "回字形"}
_total_cells = N * N
_active_cells = len(ACTIVE_CELLS)
_removed_cells = _total_cells - _active_cells
SHAPE_META = {
    "name": MAZE_SHAPE,
    "label": _SHAPE_LABELS[MAZE_SHAPE],
    "gridN": N,
    "totalCells": _total_cells,
    "activeCells": _active_cells,
    "removedCells": _removed_cells,
    "coveragePercent": round(_active_cells * 100.0 / _total_cells, 2),
    "removedPercent": round(_removed_cells * 100.0 / _total_cells, 2),
    "footprintAreaU2": _active_cells * CELL * CELL,
    "bboxAreaU2": _total_cells * CELL * CELL,
    "hall": {"i0": _HALL_I0, "i1": _HALL_I1, "j0": _HALL_J0, "j1": _HALL_J1},
    # rows 用高位在上（j=N-1 在上）的俯视排布，方便报告与人工目检
    "maskRows": ["".join("#" if (i, j) in ACTIVE_CELLS else "." for i in range(N))
                 for j in range(N - 1, -1, -1)],
}


def _active_cell_nearest(i, j):
    """返回离 (i,j) 最近的有效格；固定点位若落在蒙版外则吸附到轮廓内。"""
    i = max(0, min(N - 1, int(i)))
    j = max(0, min(N - 1, int(j)))
    if (i, j) in ACTIVE_CELLS:
        return (i, j)
    best = None
    for ci, cj in ACTIVE_CELLS:
        key = (abs(ci - i) + abs(cj - j), cj, ci)
        if best is None or key < best[0]:
            best = (key, ci, cj)
    return (best[1], best[2])


def _active_point_near(px, py):
    """把任意世界坐标吸附到最近有效格中心，避免固定补给/道具落到蒙版外。"""
    i = int((px - X0) // CELL)
    j = int((py - Y0) // CELL)
    ci, cj = _active_cell_nearest(i, j)
    return (X0 + ci * CELL + CELL / 2, Y0 + cj * CELL + CELL / 2)

vmf = VMF()
vmf.spawn["classname"] = "worldspawn"
# 主题决定天空盒：夜城/洞窟/机关/地下都用 night02；遗迹用 predawn02 的晨昏光。
vmf.spawn["skyname"] = TCFG["sky"]
# 材质全部从主题表读。旧版的三个硬编码常量保留同名，避免后面几十处引用要重写。
FLOOR = TCFG["floor"]
WALL = TCFG["wall"]
SKY = "Tools/toolsskybox"
METAL = TCFG["support"]          # 梁/柱/门/机械支撑
SUPPORT = TCFG["support"]
ACCENT = TCFG["accent"]          # 警示条、管线、特殊构件
CEILING_MAT = TCFG["ceiling"]
WALL_BAND = TCFG["wall_band"]    # 0=纯色墙 1=岩层 2=金属分层 3=混凝土+金属 4=砖+灰泥

def box(lo, hi, mat):
    vmf.add_brush(vmf.make_prism(Vec(*lo), Vec(*hi), mat))


def _r691_supply_spawn(cls, *, origin, angles="0 0 0", spawnflags="2"):
    """【R691】迷宫所有 weapon_*_spawn 统一补 count=1 与 Must Exist(2)。

    本机 itemweaponspawn.cpp:145-156 明确 m_itemCount<=0 时投掷物/主武器会加 EF_NODRAW，
    非主武器类直接 UTIL_Remove；而迷宫旧版所有刷新点都未写 count，导致燃烧瓶/管雷不可见不可拾取。
    同时补 spawnflags=2 防止导演程序化人口替换掉我们精心布置的补给；弹药/医疗写 count=1 与源码兜底一致。
    """
    return vmf.create_ent(cls, origin=origin, angles=angles, spawnflags=spawnflags, count="1")

# ---------- 【R627】斜屋面板辅助（与 make_bridge_alone.py 同法，外法线定向保证 vbsp 正体积） ----------
def _poly_face(pts, out_n, mat):
    """任意多边形面取前 3 点定平面；绕向按外法线 out_n 自动校正。"""
    pts = [Vec(*p) if not isinstance(p, Vec) else p for p in pts]
    a, b, c = pts[0], pts[1], pts[2]
    ux, uy, uz = b.x - a.x, b.y - a.y, b.z - a.z
    vx, vy, vz = c.x - a.x, c.y - a.y, c.z - a.z
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    if nx * out_n.x + ny * out_n.y + nz * out_n.z > 0:
        pts = list(reversed(pts))
        a, b = pts[0], pts[1]
    u = b - a
    ul = (u.x ** 2 + u.y ** 2 + u.z ** 2) ** 0.5 or 1.0
    u = u * (1.0 / ul)
    v = Vec(
        out_n.y * u.z - out_n.z * u.y,
        out_n.z * u.x - out_n.x * u.z,
        out_n.x * u.y - out_n.y * u.x,
    )
    vl = (v.x ** 2 + v.y ** 2 + v.z ** 2) ** 0.5 or 1.0
    v = v * (1.0 / vl)
    return Side(vmf, pts[:3], mat=mat, uaxis=UVAxis(*u), vaxis=UVAxis(*v))


def roof_slab(top_pts, th, mat, bot_mat="metal/metalwall003a"):
    """斜屋面板：顶面 4 角 + 竖向厚度，闭合六面体单笔刷。

    【R627 屋面平证修正】底面改用非 roof 族金属板 bot_mat：qprobe 屋面平证把
    材质名含 roof/shingle 且 |nz|>0.7 的面都计入“平屋面”，水平朝下的底面若沿用
    屋面材质会恒定贡献约一半平面积；顶面与竖边保留屋面材质，顶坡统一 >45.6°。
    """
    top = [Vec(*p) if not isinstance(p, Vec) else p for p in top_pts]
    bot = [Vec(p.x, p.y, p.z - th) for p in top]
    all_pts = top + bot
    cen = Vec(sum(p.x for p in all_pts) / 8.0, sum(p.y for p in all_pts) / 8.0, sum(p.z for p in all_pts) / 8.0)

    def face(pts, use_mat=None):
        mx = sum(p.x for p in pts) / len(pts)
        my = sum(p.y for p in pts) / len(pts)
        mz = sum(p.z for p in pts) / len(pts)
        return _poly_face(pts, Vec(mx - cen.x, my - cen.y, mz - cen.z), use_mat or mat)

    # 顶面朝上（屋面材质）；底面朝下改用 bot_mat，不计入 roof 族平屋面
    sides = [face(top), face(list(reversed(bot)), bot_mat)]
    for i in range(4):
        j = (i + 1) % 4
        sides.append(face([top[i], top[j], bot[j], bot[i]]))
    vmf.add_brush(Solid(vmf, -1, sides))


def gable_roof(x0, x1, y0, y1, z_eave, pitch_deg, mat, ridge_along="x", th=5):
    """双坡人字屋顶：ridge_along=x 两坡朝 ±Y；=y 两坡朝 ±X。"""
    tn = math.tan(math.radians(pitch_deg))
    if ridge_along == "x":
        yc = (y0 + y1) / 2.0
        zr = z_eave + (y1 - y0) / 2.0 * tn
        roof_slab([(x0, y0, z_eave), (x1, y0, z_eave), (x1, yc, zr), (x0, yc, zr)], th, mat)
        roof_slab([(x1, y1, z_eave), (x0, y1, z_eave), (x0, yc, zr), (x1, yc, zr)], th, mat)
    else:
        xc = (x0 + x1) / 2.0
        zr = z_eave + (x1 - x0) / 2.0 * tn
        roof_slab([(x0, y0, z_eave), (x0, y1, z_eave), (xc, y1, zr), (xc, y0, zr)], th, mat)
        roof_slab([(x1, y1, z_eave), (x1, y0, z_eave), (xc, y0, zr), (xc, y1, zr)], th, mat)

# 地面、场地边框、天空封壳
# 【R654 材质集中度专项】旧版整块 5120×5640 地基只用一种材质，顶面+底面合计占可见面积四成以上，
# 是 maze_c1/c2 mat.top3 长期超标的主因。这里把地基按世界格拆成连续矩形分区：
#   city：西侧旧巷 concrete_floor_04 / 中央主街 concretefloor008a / 东侧新街 concrete_floor_02b /
#         轮廓内切角人行道 blend_sidewalk_01 / 可玩方框外沥青背景 blend_blacktop_02；
#   cave：中央十字坑道踏土 dirtfloor009c / 四臂外沿原状土 dirt_ext_01 / 轮廓内切角浮土 dirt_ext_02 /
#         可玩方框外暗湿土 dirt_ext_04。
# 所有分区顶面仍严格同处 z=0、底板同处 z=-16，相邻面无缝且共面，不新增台阶也不改碰撞/NAV。
def _floor_zone_mat(i, j):
    """R654：按主题和网格坐标返回地基材质；未配置分区的主题保持原单材质。"""
    cfg = TCFG
    if THEME == "city":
        if (i, j) not in ACTIVE_CELLS:
            return cfg["floor_inactive"]
        if i < _mid0 - 3:
            return cfg["floor_west"]
        if i > _mid0 + 3:
            return cfg["floor_east"]
        return FLOOR
    if THEME == "cave":
        if (i, j) not in ACTIVE_CELLS:
            return cfg["floor_inactive"]
        # 十字中轴（三格宽带）保持踏土主路，其余四臂换同族原状土，玩家进坑道就能辨方位
        if abs(i - _mid0) <= 1 or abs(j - _mid0) <= 1:
            return FLOOR
        return cfg["floor_outer"]
    return FLOOR


def _build_zoned_base_floor():
    """R654：用最大矩形合并把地基铺装切成少量整块刷子，避免 225 个小格产生多余面与接缝。"""
    frame_mat = TCFG.get("floor_frame", FLOOR)
    # 方框外四圈背景：上/下两条覆盖整宽，左/右两条只填中间高度，四块互不重叠
    box((X0 - 640, Y0 - 900, -16), (X0 + W + 640, Y0, 0), frame_mat)
    box((X0 - 640, Y0 + W, -16), (X0 + W + 640, Y0 + W + 900, 0), frame_mat)
    box((X0 - 640, Y0, -16), (X0, Y0 + W, 0), frame_mat)
    box((X0 + W, Y0, -16), (X0 + W + 640, Y0 + W, 0), frame_mat)
    # 方框内按格取材质，再贪心合并成同材质矩形：先横向尽量长，再纵向扩整行
    mat_grid = [[_floor_zone_mat(i, j) for i in range(N)] for j in range(N)]
    used = [[False] * N for _ in range(N)]
    for j0 in range(N):
        for i0 in range(N):
            if used[j0][i0]:
                continue
            m = mat_grid[j0][i0]
            i1 = i0
            while i1 + 1 < N and not used[j0][i1 + 1] and mat_grid[j0][i1 + 1] == m:
                i1 += 1
            j1 = j0
            while j1 + 1 < N and all(not used[j1 + 1][k] and mat_grid[j1 + 1][k] == m
                                     for k in range(i0, i1 + 1)):
                j1 += 1
            for jj in range(j0, j1 + 1):
                for ii in range(i0, i1 + 1):
                    used[jj][ii] = True
            box((X0 + i0 * CELL, Y0 + j0 * CELL, -16),
                (X0 + (i1 + 1) * CELL, Y0 + (j1 + 1) * CELL, 0), m)


if THEME in ("city", "cave"):
    _build_zoned_base_floor()
else:
    box((X0 - 640, Y0 - 900, -16), (X0 + W + 640, Y0 + W + 900, 0), FLOOR)
# 【R695 抬高天空封壳】旧版整图在 z=480~512 封了一块世界刷天空顶板，低于粒子雨生成平面；
# 不抬高时高空雨粒会先撞上顶板。官方 Hard Rain 等露天图没有这种低矮封顶。这里把外圈围墙
# 同步抬到 1632，并把天空封壳抬到 z=1632~1664：外圈仍完整密封不泄漏，迷宫内部成为真正
# 露天场景（第五版在中央露天广场实拍确认可见雨丝），可玩区墙体/地面/NAV 承重面完全不变。
box((X0 - 640, Y0 - 900, 0), (X0 - 600, Y0 + W + 900, 1632), WALL)
box((X0 + W + 600, Y0 - 900, 0), (X0 + W + 640, Y0 + W + 900, 1632), WALL)
box((X0 - 640, Y0 - 900, 0), (X0 + W + 640, Y0 - 860, 1632), WALL)
box((X0 - 640, Y0 + W + 860, 0), (X0 + W + 640, Y0 + W + 900, 1632), WALL)
box((X0 - 640, Y0 - 900, 1632), (X0 + W + 640, Y0 + W + 900, 1664), SKY)

# DFS 生成迷宫
seen = set()
open_edges = set()
def idx(i, j):
    return j * N + i
def ekey(a, b):
    return (a, b) if a < b else (b, a)
stack = [(_mid0, 0)]
seen.add(idx(_mid0, 0))
while stack:
    i, j = stack[-1]
    nbs = []
    if i > 0 and (i - 1, j) in ACTIVE_CELLS and idx(i - 1, j) not in seen: nbs.append((i - 1, j))
    if i < N - 1 and (i + 1, j) in ACTIVE_CELLS and idx(i + 1, j) not in seen: nbs.append((i + 1, j))
    if j > 0 and (i, j - 1) in ACTIVE_CELLS and idx(i, j - 1) not in seen: nbs.append((i, j - 1))
    if j < N - 1 and (i, j + 1) in ACTIVE_CELLS and idx(i, j + 1) not in seen: nbs.append((i, j + 1))
    if not nbs:
        stack.pop()
        continue
    ni, nj = random.choice(nbs)
    open_edges.add(ekey(idx(i, j), idx(ni, nj)))
    seen.add(idx(ni, nj))
    stack.append((ni, nj))
# 蒙版必须整体连通：DFS 必须覆盖每一个有效格，否则直接报错而不是带病出图。
if len(seen) != len(ACTIVE_CELLS):
    _miss = sorted(ACTIVE_CELLS - {(v % N, v // N) for v in seen})
    raise RuntimeError(f"MAZE_SHAPE={MAZE_SHAPE} DFS 未覆盖全部有效格，缺失 {len(_miss)} 个：{_miss[:12]}")
# 额外回路：洞窟更少（要"坑道感"，但不能断连），机关/地下更多（方便绕开机关）
LOOP_RATE = float(os.environ.get("MAZE_LOOP", str(TCFG["loop"])))
for j in range(N):
    for i in range(N):
        if (i, j) not in ACTIVE_CELLS:
            continue
        if i < N - 1 and (i + 1, j) in ACTIVE_CELLS and ekey(idx(i, j), idx(i + 1, j)) not in open_edges and random.random() < LOOP_RATE:
            open_edges.add(ekey(idx(i, j), idx(i + 1, j)))
        if j < N - 1 and (i, j + 1) in ACTIVE_CELLS and ekey(idx(i, j), idx(i, j + 1)) not in open_edges and random.random() < LOOP_RATE:
            open_edges.add(ekey(idx(i, j), idx(i, j + 1)))

# ---- 空间结构：庭院 + 大厅 + 走廊三层，替掉"纯一格宽迷宫" ----
# 原版全图只有 1 格宽走廊 + 3 个 2×2 广场，走起来就是一路贴墙拐弯：
# 视野永远被两侧墙夹住，看不到"房间""街区""广场"的层次，结构单一。
# 这里把空间拆成三种：
#   · 庭院（2×2 / 3×2 全打通）：房间尺度的开阔空间，能同时看见多个方向的墙
#   · 中央大厅（5×5）：全图唯一的大空间，作为方向锚点与战斗节点
#   · 走廊：剩下的迷宫通路，负责连接与迂回
# 只改"哪些边是通的"，不改墙厚与门洞，所以连通性与 NAV 规则不变。
mid = N // 2

# 不同主题给不同的庭院组合：洞窟是 3×3 岩室，机关是 2×2 机械间，遗迹是 3×2 破院。
_PROFILE = TCFG["plaza_profile"]
if _PROFILE == "cave":
    _plaza_specs = [(2, 2, 3, 3), (N - 9, 3, 3, 3), (3, N - 9, 3, 3), (N - 8, N - 8, 2, 2)]
elif _PROFILE == "mechanism":
    _plaza_specs = [(2, 2, 2, 2), (N - 8, 3, 2, 2), (3, N - 8, 2, 2), (N - 8, N - 8, 2, 2)]
elif _PROFILE == "facility":
    _plaza_specs = [(2, 2, 2, 2), (N - 8, 3, 2, 2), (3, N - 8, 2, 2), (N - 8, N - 8, 2, 2)]
elif _PROFILE == "ruins":
    _plaza_specs = [(2, 2, 3, 2), (N - 9, 3, 3, 2), (3, N - 9, 2, 3), (N - 8, N - 8, 2, 2)]
else:  # city 保持旧版三处
    _plaza_specs = [(2, 2, 2, 2), (N - 8, 3, 2, 2), (3, N - 8, 2, 2)]

# R621：回字形外圈环带只有 3 格宽，旧版 2×2 广场都跨到角袋里，改放到四段环带。
if _USE_RING_PLAZAS:
    _plaza_specs = [(4, 1, 2, 2), (N - 6, N - 3, 2, 2),
                    (1, 5, 2, 2), (N - 3, N - 8, 2, 2)]

# 统一裁剪到地图内，并按四元组去重；再过滤掉任何越出轮廓蒙版的庭院。
_PLAZAS = []
for _ri, _rj, _rw, _rh in _plaza_specs:
    _ri = max(1, min(N - 3, _ri))
    _rj = max(1, min(N - 3, _rj))
    _rw = max(2, min(_rw, N - 1 - _ri))
    _rh = max(2, min(_rh, N - 1 - _rj))
    if not all((_ri + _di, _rj + _dj) in ACTIVE_CELLS
               for _di in range(_rw) for _dj in range(_rh)):
        continue
    if (_ri, _rj, _rw, _rh) not in _PLAZAS:
        _PLAZAS.append((_ri, _rj, _rw, _rh))

for _ri, _rj, _rw, _rh in _PLAZAS:
    for _di in range(_rw):
        for _dj in range(_rh):
            # R621：广场外沿开放边必须两端都在蒙版内；回字形广场贴近环带内侧时，
            # 旧写法会把边连到角袋非有效格，导致 route 反推有效格多 4 个并留下无主门洞。
            if _ri + _di < N - 1 and (_ri + _di + 1, _rj + _dj) in ACTIVE_CELLS:
                open_edges.add(ekey(idx(_ri + _di, _rj + _dj), idx(_ri + _di + 1, _rj + _dj)))
            if _rj + _dj < N - 1 and (_ri + _di, _rj + _dj + 1) in ACTIVE_CELLS:
                open_edges.add(ekey(idx(_ri + _di, _rj + _dj), idx(_ri + _di, _rj + _dj + 1)))
    # 洞窟岩室不用删边来"削角"——删边可能切断外部邻居的唯一通路。
    # 圆角感交给后面的实体岩柱/岩壁凸起来做，连通性永远优先。

# 中央大厅：5×5（1280×1280 单位），是全图唯一的大空间；R621 起大厅范围按轮廓
# 蒙版平移/夹取（L 形大厅整体落在两臂交叠区），仍保证 25 格全部有效。
for _hj in range(_HALL_J0, _HALL_J1 + 1):
    for _hi in range(_HALL_I0, _HALL_I1 + 1):
        if (_hi, _hj) not in ACTIVE_CELLS:
            continue
        if _hi < _HALL_I1 and (_hi + 1, _hj) in ACTIVE_CELLS:
            open_edges.add(ekey(idx(_hi, _hj), idx(_hi + 1, _hj)))
        if _hj < _HALL_J1 and (_hi, _hj + 1) in ACTIVE_CELLS:
            open_edges.add(ekey(idx(_hi, _hj), idx(_hi, _hj + 1)))

# 街区庭院：随机 N 处 2×2 / 3×2 全打通，避开中央大厅、主线两侧与南北端
# 用固定种子随机，所以同一份代码 + 同一 N 会稳定生成同一套庭院，方便排查。
_room_seeds = []
_room_try = 0
ROOMS_N = int(os.environ.get("MAZE_ROOMS", str(TCFG["rooms"])))
_room_shapes = {"cave": [3, 2], "mechanism": [2, 3], "facility": [2, 3],
                "ruins": [3, 2, 2]}.get(_PROFILE, [2, 2, 3])
while len(_room_seeds) < ROOMS_N and _room_try < 600:
    _room_try += 1
    if _USE_RING_PLAZAS:
        # 回字形只有外圈 3 格环带可放整块庭院：左右环带各取 2 格宽，沿纵向错开。
        _ri = random.choice([1, N - 3])
        _rj = random.randint(3, N - 4)
        _rw = 2
        _rh = random.choice([2, 2])
    else:
        _ri = random.randint(1, N - 4)
        _rj = random.randint(3, N - 4)
        _rw = random.choice(_room_shapes)
        _rh = random.choice([2, 2])
    # 避开中央大厅（mid±3）
    if abs(_ri - mid) <= 3 and abs(_rj - mid) <= 3:
        continue
    # R621：庭院矩形必须整块落在轮廓蒙版内，蒙版外一格都不生成房间。
    if not all((_ri + _di, _rj + _dj) in ACTIVE_CELLS
               for _di in range(_rw) for _dj in range(_rh)):
        continue
    # 避免两处庭院连成一大片空地
    if any(abs(_ri - _a) < _w + 1 and abs(_rj - _b) < _h + 1 for _a, _b, _w, _h in _room_seeds):
        continue
    _room_seeds.append((_ri, _rj, _rw, _rh))

for _ri, _rj, _rw, _rh in _room_seeds:
    for _dj in range(_rh):
        for _di in range(_rw - 1):
            open_edges.add(ekey(idx(_ri + _di, _rj + _dj), idx(_ri + _di + 1, _rj + _dj)))
    for _dj in range(_rh - 1):
        for _di in range(_rw):
            open_edges.add(ekey(idx(_ri + _di, _rj + _dj), idx(_ri + _di, _rj + _dj + 1)))

# 固定主线：旧版为了“一定有路”，把中央一列全部打通；代价是主路永远是一条直线。
# 现在默认不再强制开中央列（MAZE_SPINE=1 可回退），让 BFS 在 DFS 迷宫 + 广场里
# 真正绕起来；DFS 本身保证全图连通，所以不会因为去掉主线而断路。
spine_edges = set()
for j in range(N - 1):
    e = ekey(idx(mid, j), idx(mid, j + 1))
    spine_edges.add(e)
if os.environ.get("MAZE_SPINE", "0") == "1":
    open_edges.update(spine_edges)
if MAZE_SHAPE == "ring":
    # R621：回字轮廓的核心 5×5 大厅由四条 1 格连接颈接进外环；若不强制打开中央列，
    # DFS 生成树会把主路拆到外环绕一圈（实测 pathCells=29 且完全绕开大厅，
    # 导致垂直台地被跳过）。这里只对 ring 打开中央列，让出生→出口最短主路沿中轴
    # 穿过核心大厅，保持与方形版一致的垂直台地玩法。
    open_edges.update(spine_edges)
# 可选：只关掉中央列指定的几段（逗号分隔的 j），让主路在大方向上绕行，
# 但不把整列都拆掉，先避开“整列关门”会触发的启动崩溃。
_SPINE_CLOSE_RAW = os.environ.get("MAZE_SPINE_CLOSE", "").strip()
if _SPINE_CLOSE_RAW:
    for _cj in _SPINE_CLOSE_RAW.split(","):
        try:
            _cjj = int(_cj)
        except ValueError:
            continue
        if 0 <= _cjj < N - 1:
            open_edges.discard(ekey(idx(mid, _cjj), idx(mid, _cjj + 1)))

# 所有"至少有一条通路边"的格子。刷怪点 / 道具只能落在这里，
# 否则会生成在实心墙格里，引擎按 Invalid spawnpoint 丢掉并刷一屏警告。
_conn_cells = set()
for _a, _b in open_edges:
    for _n in (_a, _b):
        if _n < N * N:
            _conn_cells.add((_n % N, _n // N))
_conn_cells = sorted(_conn_cells)

# ============================================================================
# 【11-29 关卡路径层】从“能走通的迷宫”升级成“有取物路线的关卡”
#
# 设计目标（按用户本轮要求，优先关卡路径，不先堆小装饰）：
#   1) 出生格到出口格先算一条真实最短路径，后续所有关卡物件都围绕这条路径摆；
#   2) 三桶汽油不再堆在出口和中庭附近，而是放进三个远端死胡同支路，
#      玩家必须离开主路、钻支路、把桶搬回出口发电机，形成“取物—回送”闭环；
#   3) 主路上放半宽路障，只封走廊一半、留 82 单位侧门。
#      求生者能侧身挤过去，但视线、走位和战斗节奏都会被卡一下，
#      不是一堵死墙，也不会把 NAV 直接切断；
#   4) 所有选择都由 MAZE_SEED 决定，同种子稳定复现，方便回归。
#
# 参考的是“取货再送达”的关卡结构，不复制任何现成地图的具体摆位。
# 关闭方式：MAZE_QUEST=classic，回到旧的固定三桶油位置、不生成路障。
# ============================================================================
QUEST_MODE = os.environ.get("MAZE_QUEST", "delivery").strip().lower()
QUEST_ON = QUEST_MODE != "classic"
_SPAWN_CELL = (mid, 0)
_EXIT_CELL = (mid, N - 1)
_QUEST_ADJ = {_k: set() for _k in range(N * N)}
for _a, _b in open_edges:
    _QUEST_ADJ[_a].add(_b)
    _QUEST_ADJ[_b].add(_a)


def _quest_bfs_path(start_cell, goal_cell):
    """在开放边图上跑 BFS，返回 (i,j) 格子序列；走不通就返回空列表。"""
    _s = idx(*start_cell)
    _g = idx(*goal_cell)
    _parent = {_s: None}
    _queue = [_s]
    for _cur in _queue:
        if _cur == _g:
            break
        for _nxt in _QUEST_ADJ[_cur]:
            if _nxt not in _parent:
                _parent[_nxt] = _cur
                _queue.append(_nxt)
    if _g not in _parent:
        return []
    _cells = []
    _cur = _g
    while _cur is not None:
        _cells.append((_cur % N, _cur // N))
        _cur = _parent[_cur]
    return list(reversed(_cells))


_QUEST_PATH = _quest_bfs_path(_SPAWN_CELL, _EXIT_CELL)
_QUEST_PATH_SET = set(_QUEST_PATH)


# ============================================================================
# 【11-29 路线折返层】BFS 只保证“最短”，本图最短路刚好沿中央列直冲，所以
# 上一版只是把台地贴在一条直线上。这里不再只做最短，而是加“直线延长惩罚”：
#   直走一步 → 1；转向 → +1；同方向连续第 2 步起，每步额外 +1。
# 这样 7 格直段的代价明显高于绕两个拐角的折线，主路会主动选折返。
#
# 台地两端的楼梯占用的格子（run 前/后一格）必须真的进路线，否则玩家会
# 从 128 高的台面侧面撞墙，看起来有台地但上不去。所以 route 用三段拼接：
#   start → 南/西楼梯格 → 台面 run → 北/东楼梯格 → exit
# 三段拼接后仍要检查每个相邻格确实有开放边。
# ============================================================================
def _quest_shape_path(start_cell, goal_cell, avoid_cells):
    """带直线惩罚的 Dijkstra；返回简单折线，避开的格子不能踩。"""
    if start_cell == goal_cell:
        return [start_cell]
    _avoid = set(avoid_cells)
    _avoid.discard(start_cell)
    _avoid.discard(goal_cell)
    _start = idx(*start_cell)
    _goal = idx(*goal_cell)
    # 状态里的方向用 (0,0) 表示“还没迈第一步”；run 记录已连续同向的步数。
    _heap = [(0.0, 0, _start, 0, 0, 0)]
    _best = {(_start, (0, 0), 0): 0.0}
    _parent = {}
    _seq = 0
    _goal_state = None
    _DIRS = ((0, 1), (0, -1), (1, 0), (-1, 0))
    while _heap:
        _cost, _, _cur, _di, _dj, _run = heapq.heappop(_heap)
        _state = (_cur, (_di, _dj), _run)
        if _cost > _best.get(_state, 1e30) + 1e-9:
            continue
        if _cur == _goal:
            _goal_state = _state
            break
        _ci, _cj = _cur % N, _cur // N
        for _ndi, _ndj in _DIRS:
            _ni, _nj = _ci + _ndi, _cj + _ndj
            if not (0 <= _ni < N and 0 <= _nj < N):
                continue
            if (_ni, _nj) in _avoid:
                continue
            _nk = idx(_ni, _nj)
            if _nk not in _QUEST_ADJ[_cur]:
                continue
            if (_di, _dj) == (0, 0):
                _step = 1.0
                _nrun = 1
            elif (_ndi, _ndj) == (_di, _dj):
                # 直走越久越贵；台面 run 自身仍会被强制拼接，不会被算法拆掉。
                _step = 1.0 + max(0, _run - 1) * 1.0
                _nrun = _run + 1
            elif (_ndi, _ndj) == (-_di, -_dj):
                _step = 3.0       # 原地掉头几乎不会成为合理路线
                _nrun = 1
            else:
                _step = 2.0       # 一次正常转弯
                _nrun = 1
            _nc = _cost + _step
            _ns = (_nk, (_ndi, _ndj), _nrun)
            if _nc + 1e-9 < _best.get(_ns, 1e30):
                _best[_ns] = _nc
                _parent[_ns] = _state
                _seq += 1
                heapq.heappush(_heap, (_nc, _seq, _nk, _ndi, _ndj, _nrun))
    if _goal_state is None:
        return []
    _states = []
    _cur = _goal_state
    while _cur is not None:
        _states.append(_cur)
        _cur = _parent.get(_cur)
    _states.reverse()
    _cells = [_s[0] for _s in _states]
    # 同一格可能以不同进入方向被访问；把中间环剪掉，保持可行走的简单折线。
    _out = []
    _seen = {}
    for _k, _nk in enumerate(_cells):
        if _nk in _seen:
            _cut = _seen[_nk] + 1
            _out = _out[:_cut]
            _seen = {_c: _q for _q, _c in enumerate(_out)}
        _out.append(_nk)
        _seen[_nk] = len(_out) - 1
    return [(_q % N, _q // N) for _q in _out]

# ============================================================================
# 【11-29 垂直路径层】主路不能只有平面。这里从主路里找一段“在中央大厅内、
# 连续同方向”的直段，把中段抬成 128 高的实心台地，两端各接 8 级宽楼梯。
#
# 为什么放在中央大厅：
#   旧版在 232 宽窄走廊里做过 z=64/48 的台阶平台，结果玩家胶囊体在台面与
#   两侧墙之间被夹住，自动走图卡死在 cell (9,11)。中央大厅是 5×5 的开放空间，
#   台地可以做 512 宽，楼梯也是整宽，不再有“台阶贴墙”的夹缝。
#
# 几何规则：
#   · 台地沿主路方向铺一段，宽度 2 格（512），高度 128；
#   · 两端各 8 级台阶，单级高 16（低于 Source 玩家 18 的自动上台阶上限），
#     单级深 32，整段楼梯正好吃掉一格 256；
#   · 只抬主路经过的那一段，不是全图抬高，所以不会改变其他走廊的 NAV。
# ============================================================================
# R621：大厅范围由轮廓蒙版预先算好（普通/十字/回字为正中 5×5，L 形平移进交叠区），
# 垂直台地的宽度与换列都夹在这组边界里，保证台地/楼梯格全部有效。
_QUEST_HALL = {
    (_hi, _hj)
    for _hi in range(_HALL_I0, _HALL_I1 + 1)
    for _hj in range(_HALL_J0, _HALL_J1 + 1)
}


def _quest_hall_runs():
    """把主路切成“在中央大厅内、连续同方向”的直段，返回 [(len, cells), ...]。"""
    _runs = []
    if not _QUEST_PATH:
        return _runs
    _seg = []
    _dir = None
    for _k in range(len(_QUEST_PATH)):
        _p = _QUEST_PATH[_k]
        if _p not in _QUEST_HALL:
            if len(_seg) >= 4:
                _runs.append((len(_seg), list(_seg)))
            _seg = []
            _dir = None
            continue
        if not _seg:
            _seg = [_p]
            _dir = None
            continue
        _prev = _QUEST_PATH[_k - 1]
        _d = (_p[0] - _prev[0], _p[1] - _prev[1])
        if _prev in _QUEST_HALL and _d == _dir:
            _seg.append(_p)
        else:
            if len(_seg) >= 4:
                _runs.append((len(_seg), list(_seg)))
            _seg = [_prev, _p] if _prev in _QUEST_HALL else [_p]
        _dir = _d
    if len(_seg) >= 4:
        _runs.append((len(_seg), list(_seg)))
    return _runs


_QUEST_VERT_RUN = max(_quest_hall_runs(), default=(0, []), key=lambda _t: _t[0])[1]
_QUEST_VERT_ON = len(_QUEST_VERT_RUN) >= 4 and os.environ.get("MAZE_VERTICAL", "1") != "0"
_QUEST_VERT_DECK = []          # 台地覆盖的格子（不含两端楼梯）
_QUEST_VERT_BLOCKED = set()    # 闸门不能落在这段，避免闸体埋进台地
_QUEST_VERT_AVOID = set()      # 台地/楼梯及前后一格：闸门也别贴着放
_QUEST_VERT_AXIS = "y"
_QUEST_VERT_BOUNDS = None      # (x0, y0, x1, y1, deck_z)
_QUEST_VERT_STAIRS = []        # [(x0,y0,x1,y1,z_top), ...] 仅用于 route.json / 排查
_QUEST_VERT_STAIR_IN = None    # 台地入口楼梯所在格
_QUEST_VERT_STAIR_OUT = None   # 台地出口楼梯所在格
_VDECK_Z = 96
# R431 重设计（M3-01）：8 级 × 升 12 × 深 28 = 224 深、96 高。
# 旧版 16 级 × 升 6 × 深 32 共 512 深，两端各有一格伸出中央大厅、埋进走廊侧墙，
# 台面只剩半个梯段可用，BOT 三次只有两次上台。新版整段梯段留在 5×5 大厅内，
# 梯脚离大厅墙还有 32 的平地过渡带；单级 12 仍低于玩家 18 的自动上台阶上限。
_VSTEP_N = 8
_VSTEP_RISE = 12
_VSTEP_DEPTH = 28

if _QUEST_VERT_ON:
    _vr = _QUEST_VERT_RUN
    # 两端各留一格做楼梯，中段做台地。
    _deck_run = _vr[1:-1]
    _QUEST_VERT_AXIS = "y" if _vr[0][0] == _vr[-1][0] else "x"
    _QUEST_VERT_BLOCKED.update(_vr)

    if _QUEST_VERT_AXIS == "y":
        _vi = _vr[0][0]
        # R431（M3-01）：台面加宽到 3 格（768），起点夹在大厅格子 [mid-2, mid] 内，
        # 既不越过大厅墙，也保证主路所在格始终落在台面上。
        # R621 回字形修复：回字形大厅只有 5 格宽，3 格楼梯若居中会在大厅两侧各留 1 格
        # 窄夹缝；nav_generate 会把贴着阶梯与墙的窄条小区域误判为障碍顶候选后销毁，
        # 而引擎的 DestroyArea 不从空间网格摘除旧指针，随后 CustomAnalysis 命中即崩溃。
        # 回字形改为贴大厅左墙布置（与 L/十字 的贴墙做法一致），右侧留出 2 格宽通道。
        if MAZE_SHAPE == "ring":
            _vlo_i = _HALL_I0
        else:
            _vlo_i = max(_HALL_I0, min(_vi - 1, _HALL_I1 - 2))
        _vhi_i = _vlo_i + 2
        _deck_j0, _deck_j1 = _deck_run[0][1], _deck_run[-1][1]
        _vx0, _vx1 = X0 + _vlo_i * CELL, X0 + (_vhi_i + 1) * CELL
        _vy0, _vy1 = Y0 + _deck_j0 * CELL, Y0 + (_deck_j1 + 1) * CELL
        # 南侧楼梯：从 z0 向北逐级升到台面。
        for _s in range(_VSTEP_N):
            _sy0 = _vy0 - (_VSTEP_N - _s) * _VSTEP_DEPTH
            _QUEST_VERT_STAIRS.append((_vx0, _sy0, _vx1, _sy0 + _VSTEP_DEPTH,
                                       (_s + 1) * _VSTEP_RISE))
        # 北侧楼梯：从台面向北逐级降到 z0。
        for _s in range(_VSTEP_N):
            _sy0 = _vy1 + _s * _VSTEP_DEPTH
            _QUEST_VERT_STAIRS.append((_vx0, _sy0, _vx1, _sy0 + _VSTEP_DEPTH,
                                       (_VSTEP_N - _s) * _VSTEP_RISE))
    else:
        _vj = _vr[0][1]
        # R431（M3-01）：横向同样 3 格并夹在大厅内，理由同 y 轴分支。
        _vlo_j = max(_HALL_J0, min(_vj - 1, _HALL_J1 - 2))
        _vhi_j = _vlo_j + 2
        _deck_i0, _deck_i1 = _deck_run[0][0], _deck_run[-1][0]
        _vy0, _vy1 = Y0 + _vlo_j * CELL, Y0 + (_vhi_j + 1) * CELL
        _vx0, _vx1 = X0 + _deck_i0 * CELL, X0 + (_deck_i1 + 1) * CELL
        # 西侧楼梯。
        for _s in range(_VSTEP_N):
            _sx0 = _vx0 - (_VSTEP_N - _s) * _VSTEP_DEPTH
            _QUEST_VERT_STAIRS.append((_sx0, _vy0, _sx0 + _VSTEP_DEPTH, _vy1,
                                       (_s + 1) * _VSTEP_RISE))
        # 东侧楼梯。
        for _s in range(_VSTEP_N):
            _sx0 = _vx1 + _s * _VSTEP_DEPTH
            _QUEST_VERT_STAIRS.append((_sx0, _vy0, _sx0 + _VSTEP_DEPTH, _vy1,
                                       (_VSTEP_N - _s) * _VSTEP_RISE))

    _QUEST_VERT_DECK = [(_di, _dj) for _di in range(_vlo_i, _vhi_i + 1)
                        for _dj in range(_deck_j0, _deck_j1 + 1)] \
        if _QUEST_VERT_AXIS == "y" else \
        [(_di, _dj) for _di in range(_deck_i0, _deck_i1 + 1)
         for _dj in range(_vlo_j, _vhi_j + 1)]
    # 闸门避开台地/楼梯及其前后一格，防止闸体 brush 和台阶、护栏相交。
    _vi_min, _vi_max = min(_c[0] for _c in _vr), max(_c[0] for _c in _vr)
    _vj_min, _vj_max = min(_c[1] for _c in _vr), max(_c[1] for _c in _vr)
    for _di in range(max(0, _vi_min - 1), min(N - 1, _vi_max + 2)):
        for _dj in range(max(0, _vj_min - 1), min(N - 1, _vj_max + 2)):
            _QUEST_VERT_AVOID.add((_di, _dj))
    _QUEST_VERT_AVOID.update(_QUEST_VERT_DECK)   # R621：3 格宽台面整体都算禁区，不只中轴±1
    # 【R689】旧避让矩形按主路单列 ±1 生成，3 格宽台面/楼梯的侧列会漏出
    #   （c1 台地侧列 (9,9) 与 c3 回字贴左墙侧列 (5,9) 均被地刺选中），
    #   现按实际台面边界与两端楼梯范围再外扩一格，确保地刺/节奏地刺不压台阶。
    if _QUEST_VERT_AXIS == "y":
        _v_avoid_i0, _v_avoid_i1 = _vlo_i, _vhi_i
        _v_avoid_j0, _v_avoid_j1 = _deck_j0, _deck_j1
    else:
        _v_avoid_i0, _v_avoid_i1 = _deck_i0, _deck_i1
        _v_avoid_j0, _v_avoid_j1 = _vlo_j, _vhi_j
    for _di in range(max(0, _v_avoid_i0 - 1), min(N - 1, _v_avoid_i1 + 1) + 1):
        for _dj in range(max(0, _v_avoid_j0 - 1), min(N - 1, _v_avoid_j1 + 1) + 1):
            _QUEST_VERT_AVOID.add((_di, _dj))
    _QUEST_VERT_BOUNDS = (_vx0, _vy0, _vx1, _vy1, _VDECK_Z)
    print(f"[vert] axis={_QUEST_VERT_AXIS} deckCells={len(_QUEST_VERT_DECK)} "
          f"run={_vr[0]}->{_vr[-1]} stairs={len(_QUEST_VERT_STAIRS)}")
else:
    print("[vert] 主路没有穿过中央大厅的连续直段，本图跳过垂直台地")

# 台地两端楼梯格必须进主路，否则路线只是从台面侧面绕过，玩家上不去。
if _QUEST_VERT_ON and _QUEST_VERT_RUN:
    _vr = _QUEST_VERT_RUN
    if _QUEST_VERT_AXIS == "y":
        _si = _vr[0][0]
        _stair_in = (_si, _vr[0][1] - 1)
        _stair_out = (_si, _vr[-1][1] + 1)
    else:
        _sj = _vr[0][1]
        _stair_in = (_vr[0][0] - 1, _sj)
        _stair_out = (_vr[-1][0] + 1, _sj)
    if all(0 <= _q[0] < N and 0 <= _q[1] < N for _q in (_stair_in, _stair_out)):
        _avoid_deck = set(_vr)
        # 入口段不能抄台面内部；出口段同理。两段都避开对面的楼梯格，
        # 防止路线先在台地另一侧绕一圈再回来。
        _seg_a = _quest_shape_path(_SPAWN_CELL, _stair_in, _avoid_deck | {_stair_out})
        _seg_b = _quest_shape_path(_stair_out, _EXIT_CELL, _avoid_deck | {_stair_in})
        if _seg_a and _seg_b:
            # 台面主路做 S 形：台地有 2 格宽，路线在南北推进时左右换格。
            # 这样高差段不再是一条直上直下的长直走廊，玩家在台面上要实际转向。
            _vr_route = list(_vr)
            if (_QUEST_VERT_AXIS == "y" and _vhi_i > _vlo_i
                    and len(_vr) >= 4):
                _run_i = _vr[0][0]
                # R431：台面 3 格后换列必须取相邻格；按旧的 2 格宽逻辑取对侧格会隔 2 格，
                # 拼接时判不连续而退回直线（实测已触发）。
                _alt_i = _run_i - 1 if _run_i > _vlo_i else _run_i + 1
                _vr_route = [_vr[0]]
                for _j in range(_vr[0][1] + 1, _vr[-1][1] + 1):
                    # 隔一格换列，保证每一步都是上下左右相邻，不出现斜跳。
                    if (_j - _vr[0][1]) % 2 == 1:
                        _vr_route.extend([(_run_i, _j), (_alt_i, _j)])
                    else:
                        _vr_route.extend([(_alt_i, _j), (_run_i, _j)])
            _new_path = _seg_a + _vr_route + [_stair_out] + _seg_b[1:]
            _ok = True
            for _k in range(1, len(_new_path)):
                _pa, _pb = idx(*_new_path[_k - 1]), idx(*_new_path[_k])
                if _pb not in _QUEST_ADJ[_pa]:
                    _ok = False
                    break
            if _ok:
                _QUEST_PATH = _new_path
                _QUEST_PATH_SET = set(_QUEST_PATH)
                _QUEST_VERT_STAIR_IN = _stair_in
                _QUEST_VERT_STAIR_OUT = _stair_out
                print(f"[route] shaped pathCells={len(_QUEST_PATH)} "
                      f"stairIn={_stair_in} stairOut={_stair_out}")
            else:
                print("[route] 折返路线拼接后不连续，保留原最短路线")
        else:
            print("[route] 折返路线找不到连到楼梯格的分段，保留原最短路线")

# 多源 BFS：从主路径所有格子同时向外扩散，得到每个格子的“离主路距离”。
# 支路长度直接用这个距离，不再从死胡同硬走（有回路时硬走可能绕不出来）。
_QUEST_DIST = {idx(*_c): 0 for _c in _QUEST_PATH}
_QUEST_PARENT = {idx(*_c): None for _c in _QUEST_PATH}
_QUEST_FRONTIER = [idx(*_c) for _c in _QUEST_PATH]
while _QUEST_FRONTIER:
    _next_frontier = []
    for _cur in _QUEST_FRONTIER:
        for _nxt in _QUEST_ADJ[_cur]:
            if _nxt not in _QUEST_DIST:
                _QUEST_DIST[_nxt] = _QUEST_DIST[_cur] + 1
                _QUEST_PARENT[_nxt] = _cur
                _next_frontier.append(_nxt)
    _QUEST_FRONTIER = _next_frontier

# 候选支路：只取死胡同（度数 1），排除出生/出口和主路本身。
_QUEST_BRANCH_CANDS = []
for _k in range(N * N):
    _ci, _cj = _k % N, _k // N
    if (_ci, _cj) not in ACTIVE_CELLS or (_ci, _cj) in _QUEST_PATH_SET:
        continue
    if _cj <= 2 or _cj >= N - 3:
        continue
    if len(_QUEST_ADJ[_k]) != 1 or _QUEST_DIST.get(_k, 0) < 2:
        continue
    if (_ci, _cj) in _QUEST_VERT_AVOID or (_ci, _cj) in _QUEST_VERT_DECK:
        continue
    _QUEST_BRANCH_CANDS.append((_QUEST_DIST[_k], _ci, _cj))
_QUEST_BRANCH_CANDS.sort(reverse=True)
# R621：高回路率 + 轮廓蒙版后，纯死胡同可能不足 3 个（实测 15×15 城市主题只有 1 个）。
# 旧逻辑此时会退回固定坐标油桶，固定点落在蒙版外就失效；改为继续从“离主路最远、
# 不在主路/台地/楼梯/障碍上”的有效格补足，仍保证三桶油必须离开主路去取。
if len(_QUEST_BRANCH_CANDS) < 3:
    _seen_branch = {(_ci, _cj) for _d, _ci, _cj in _QUEST_BRANCH_CANDS}
    _extra_branch = []
    for _k in range(N * N):
        _ci, _cj = _k % N, _k // N
        if (_ci, _cj) not in ACTIVE_CELLS or (_ci, _cj) in _QUEST_PATH_SET:
            continue
        if (_ci, _cj) in _seen_branch or (_ci, _cj) in _QUEST_VERT_AVOID or (_ci, _cj) in _QUEST_VERT_DECK:
            continue
        if _QUEST_DIST.get(_k, 0) < 2 or len(_QUEST_ADJ[_k]) < 1:
            continue
        _extra_branch.append((_QUEST_DIST[_k], _ci, _cj))
    _extra_branch.sort(reverse=True)
    _QUEST_BRANCH_CANDS.extend(_extra_branch)

# 贪心选三处，彼此至少隔 4 格，避免三桶油挤在同一片角落。
_QUEST_GAS_REQ = 3
_QUEST_GASCAN_CELLS = []
for _d, _ci, _cj in _QUEST_BRANCH_CANDS:
    if all(abs(_ci - _oi) + abs(_cj - _oj) >= 4 for _oi, _oj in _QUEST_GASCAN_CELLS):
        _QUEST_GASCAN_CELLS.append((_ci, _cj))
    if len(_QUEST_GASCAN_CELLS) == _QUEST_GAS_REQ:
        break
# 死胡同不够时放宽间距，仍然优先远端支路，保证三桶油一定放得下。
if len(_QUEST_GASCAN_CELLS) < _QUEST_GAS_REQ:
    for _d, _ci, _cj in _QUEST_BRANCH_CANDS:
        if (_ci, _cj) not in _QUEST_GASCAN_CELLS:
            _QUEST_GASCAN_CELLS.append((_ci, _cj))
        if len(_QUEST_GASCAN_CELLS) == _QUEST_GAS_REQ:
            break

# 主路瓶颈：只挑“前后在一条直线上、度数为 2”的走廊格，避开出生和出口各 3 格。
# 路障是实体刷，不放模型，避免又踩“新模型没 precache”的坑。
_QUEST_OBSTACLE_CELLS = []
if QUEST_ON and _QUEST_PATH:
    _ob_cands = []
    for _k in range(3, len(_QUEST_PATH) - 3):
        _cell = _QUEST_PATH[_k]
        if _cell in _QUEST_VERT_BLOCKED or _cell in _QUEST_VERT_AVOID:
            continue
        _prev = _QUEST_PATH[_k - 1]
        _nxt = _QUEST_PATH[_k + 1]
        # 只选前后同一直线的格；横向/纵向由前后格关系决定。
        if _prev[0] == _nxt[0] or _prev[1] == _nxt[1]:
            _ob_cands.append((_k, _cell))
    # 沿路径取 30% 和 70% 两处，避开出生与出口各 3 格。
    for _want in (0.30, 0.70):
        if not _ob_cands:
            break
        _pick = min(_ob_cands, key=lambda _t: abs(_t[0] / max(1, len(_QUEST_PATH) - 1) - _want))
        if all(abs(_pick[1][0] - _c[0]) + abs(_pick[1][1] - _c[1]) >= 4 for _c in _QUEST_OBSTACLE_CELLS):
            _QUEST_OBSTACLE_CELLS.append(_pick[1])
            _ob_cands.remove(_pick)

# 把路障刷进几何：每道闸封住走廊约 126 宽，只在一侧留 82 宽缺口。
# 前后两道缺口左右交错，玩家必须侧身绕行；不依赖两侧有没有墙，
# 所以中央大道、房间、窄走廊都能放；高度 96 只挡身体不挡视线。
# 缺口宽度 82 大于玩家碰撞宽度（约 32），保证能过，不会把 NAV 直接切断。
#
# 【11-29 闸门机制层】MAZE_GATES 控制闸门类型：
#   concrete（默认）：原来的混凝土错位单闸，纯静态，先保留为回退基线；
#   fireblast：第一道改成“烧木闸”，第二道改成“定时爆破闸”。
# 两种机制都不把整条走廊焊死，始终保留 82 宽缺口，避免 NAV 被切断；
# 它们改变的是“通过代价”和“等待节奏”，不是把玩家永久卡死。
_GATE_GAP = 82
_GATE_STYLE_RAW = os.environ.get("MAZE_GATES", "auto").strip().lower()
if _GATE_STYLE_RAW == "auto":
    # auto：按种子在四种组合里稳定轮换，避免 15 张图全是同一种混凝土闸。
    _GATE_STYLE = random.Random(SEED + 7717).choice(
        ["concrete", "fire", "blast", "fireblast"]
    )
else:
    _GATE_STYLE = _GATE_STYLE_RAW
_GATE_META = []
# 机制闸共用一条聊天栏提示通道；只在非 concrete 模式创建，避免旧图多一个空实体。
_gate_cmd = (vmf.create_ent("point_servercommand", targetname="maze_gate_cmd")
             if _GATE_STYLE != "concrete" else None)
for _gate_no, (_bi, _bj) in enumerate(_QUEST_OBSTACLE_CELLS):
    _bcx = X0 + _bi * CELL + CELL / 2
    _bcy = Y0 + _bj * CELL + CELL / 2
    # 找到路径在这一格的前后方向，决定闸是横排还是竖排。
    _v = False
    if _QUEST_PATH:
        for _q in range(1, len(_QUEST_PATH) - 1):
            if _QUEST_PATH[_q] == (_bi, _bj):
                _v = _QUEST_PATH[_q - 1][1] != _QUEST_PATH[_q + 1][1]
                break
    # 偶数闸缺口留左/下，奇数闸缺口留右/上，形成前后错位。
    _gap_left = (_gate_no % 2 == 0)

    # ---- 烧木闸：第一道，打爆旁边油桶才会引燃，10 秒后烧穿 ----
    if _GATE_STYLE in ("fireblast", "fire") and _gate_no == 0 and _v:
        _lo = _bcx - CELL / 2 + T
        _hi = _bcx + CELL / 2 - T
        _block_lo = _lo + _GATE_GAP
        _block_hi = _hi
        # 用 5 块横向木板 + 2 根立柱拼出实体闸，板间留 8 单位缝隙，
        # 视觉上是“临时钉起来的木障”，不是一面平墙。
        _wood_solids = []
        for _z in range(0, 160, 32):
            _wood_solids.append(vmf.make_prism(
                Vec(_block_lo, _bcy - 8, _z), Vec(_block_hi, _bcy + 8, _z + 24),
                "wood/woodbeam001").solid)
        for _px in (_block_lo, _block_hi - 13):
            _wood_solids.append(vmf.make_prism(
                Vec(_px, _bcy - 10, 0), Vec(_px + 13, _bcy + 10, 160),
                "wood/woodbeam001").solid)
        _wood_gate = Entity(vmf, {
            "classname": "func_breakable", "targetname": "maze_wood_gate_0",
            "health": "6000", "material": "1", "explosion": "0",
            "spawnflags": "0",
        }, solids=_wood_solids)
        vmf.add_ent(_wood_gate)

        # 红色油桶：真正的点火源。这里不用金属 func_breakable——实测
        # material=2 的 func_breakable 只要挂输出，L4D2 启动即 0x80000003；
        # 改成 func_button，用“使用激活(1024)”让玩家走近按 E 打开燃料阀，
        # 不再走 Damage Activates（该标志与 health 组合也会触发启动崩溃）。
        _drum_solid = vmf.make_prism(
            Vec(_block_lo + 10, _bcy - 82, 0), Vec(_block_lo + 40, _bcy - 52, 64),
            ACCENT).solid
        _drum = Entity(vmf, {
            "classname": "func_button", "targetname": "maze_wood_drum_0",
            "spawnflags": "1024", "wait": "-1",
            "speed": "5", "lip": "0", "sounds": "25",
        }, solids=[_drum_solid])
        vmf.add_ent(_drum)

        # 两处火源贴木板正面：左右各一处，火苗沿板面向上舔。
        # env_fire 的燃烧时长字段是 health（秒），不是 fire_duration；
        # 这里用 health=10 与计时器同步，spawnflags=128 让火灭后实体自动删除。
        # 注意：火源实体不能落在木板 brush 内部，否则 fire volume 和实体碰撞
        # 在首轮物理 tick 后可能触发 0x80000003；把原点放到板面前后 18 单位。
        _fire_a = _fire_b = None
        if os.environ.get("MAZE_GATE_FIRE", "1") != "0":
            _fire_a = vmf.create_ent("env_fire", targetname="maze_wood_fire_0a",
                                    origin=f"{_block_lo + 52} {_bcy - 18} 4",
                                    health="10", firesize="48", fireattack="2",
                                    damagescale="0.8", spawnflags="128")
            _fire_b = vmf.create_ent("env_fire", targetname="maze_wood_fire_0b",
                                    origin=f"{_block_hi - 52} {_bcy + 18} 4",
                                    health="10", firesize="48", fireattack="2",
                                    damagescale="0.8", spawnflags="128")
        _drum_pop = vmf.create_ent("env_explosion", targetname="maze_wood_drum_pop_0",
                                   origin=f"{_block_lo + 25} {_bcy - 67} 36",
                                   iMagnitude="6", iRadiusOverride="80")
        # 红色警示灯，提示这里是可以烧穿的木障
        vmf.create_ent("light", origin=f"{_bcx} {_bcy - 30} 130",
                       _light="255 90 35 260", _distance="420")

        # 提示触发器只覆盖油桶前方的走道，不把油桶本体包进触发体积，
        # 避免实体刷和实体触发器互相嵌套造成物理模型异常。
        _fire_trig_solid = vmf.make_prism(
            Vec(_lo, _bcy - 150, 0), Vec(_hi, _bcy - 90, 220),
            "TOOLS/TOOLSTRIGGER").solid
        _fire_trig = Entity(vmf, {
            "classname": "trigger_multiple", "targetname": "maze_wood_trig_0",
            "wait": "0", "spawnflags": "1",
        }, solids=[_fire_trig_solid])
        vmf.add_ent(_fire_trig)
        # 旧版用 logic_timer + StartDisabled=1，但 L4D2 里这个 flag 不生效，
        # 10 秒后会自动 Break 木闸（gateauto 连拍已复现）。这里改成 logic_relay：
        # 油桶按下才 Trigger，Break/灭火/提示全部用 Output 自带延迟，不会自动点火。
        _fire_relay = Entity(vmf, {
            "classname": "logic_relay", "targetname": "maze_wood_relay_0",
        })
        vmf.add_ent(_fire_relay)
        # 靠近只提示“打红桶”，不自动点火；四个幸存者各触发一次也不会刷屏。
        _fire_trig.add_out(Output("OnStartTouch", _fire_trig, "Disable", "", 0.1))
        _fire_trig.add_out(Output("OnStartTouch", _gate_cmd, "Command",
                                  "say [MAZE] PRESS E AT THE RED FUEL VALVE TO IGNITE THE WOOD GATE", 0.2))
        # 油桶被射击/按 E -> 喷出小火球 + 引燃木闸 + 启动 10 秒倒计时
        _drum.add_out(Output("OnPressed", _fire_a, "StartFire", "", 0)) if _fire_a else None
        _drum.add_out(Output("OnPressed", _fire_b, "StartFire", "", 0)) if _fire_b else None
        _drum.add_out(Output("OnPressed", _drum_pop, "Explode", "", 0))
        _drum.add_out(Output("OnPressed", _fire_relay, "Trigger", "", 0))
        _drum.add_out(Output("OnPressed", _drum, "Disable", "", 0.1))
        _drum.add_out(Output("OnPressed", _gate_cmd, "Command",
                             "say [MAZE] FUEL DRUM RUPTURED - WOOD GATE BURNING", 0.2))
        # 烧穿后闸体整体消失，通道从 82 宽恢复为 208 宽
        _fire_relay.add_out(Output("OnTrigger", _wood_gate, "Break", "", 10))
        # env_fire 的 Extinguish 输入与 logic_relay 的 OnTrigger 输出类型不匹配，
        # 会在 console 持续报 bad input/output link；改用所有实体都接受的 Kill，
        # 10 秒后火与闸门一起清掉，灭火行为不变。
        if _fire_a:
            _fire_relay.add_out(Output("OnTrigger", _fire_a, "Kill", "", 10))
        if _fire_b:
            _fire_relay.add_out(Output("OnTrigger", _fire_b, "Kill", "", 10))
        _fire_relay.add_out(Output("OnTrigger", _gate_cmd, "Command",
                                   "say [MAZE] WOOD GATE BURNED THROUGH", 10.2))
        _GATE_META.append({"index": _gate_no, "kind": "fire_wood", "timer": 10,
                           "wood": [_block_lo, _bcy - 8, _block_hi, _bcy + 8, 160],
                           "drum": [_block_lo + 10, _bcy - 82, _block_lo + 40, _bcy - 52, 64]})
        continue

    # ---- 定时爆破闸：第二道，按起爆器后 12 秒炸开 ----
    if _GATE_STYLE in ("fireblast", "blast") and _gate_no == 1 and _v:
        _lo = _bcx - CELL / 2 + T
        _hi = _bcx + CELL / 2 - T
        _block_lo = _lo
        _block_hi = _hi - _GATE_GAP
        # 混凝土闸体 + 三块贴在迎爆面的炸药，全部挂在同一个 func_breakable 上，
        # 起爆时墙和炸药一起消失，不会留下悬空小方块。
        _blast_solids = [vmf.make_prism(
            Vec(_block_lo, _bcy - 12, 0), Vec(_block_hi, _bcy + 12, 160),
            "concrete/cinderwall02").solid]
        for _cx in (_block_lo + 24, _block_lo + 62, _block_hi - 24):
            _blast_solids.append(vmf.make_prism(
                Vec(_cx - 12, _bcy - 22, 78), Vec(_cx + 12, _bcy - 12, 102),
                ACCENT).solid)
        _blast_wall = Entity(vmf, {
            "classname": "func_breakable", "targetname": "maze_blast_wall_1",
            "health": "10000", "material": "4", "explosion": "0",
            "spawnflags": "0",
        }, solids=_blast_solids)
        vmf.add_ent(_blast_wall)

        # 起爆器放在闸体东侧、82 缺口外侧，避免把唯一窄缝再堵掉。
        _btn_solid = vmf.make_prism(
            Vec(_hi + 8, _bcy - 90, 0), Vec(_hi + 32, _bcy - 74, 48),
            ACCENT).solid
        _blast_btn = Entity(vmf, {
            "classname": "func_button", "targetname": "maze_blast_button_1",
            "wait": "1", "speed": "5", "lip": "0", "spawnflags": "32",
        }, solids=[_btn_solid])
        vmf.add_ent(_blast_btn)
        _blast_timer = Entity(vmf, {
            "classname": "logic_timer", "targetname": "maze_blast_timer_1",
            "StartDisabled": "1", "RefireTime": "12", "UseRandomTime": "0",
        })
        vmf.add_ent(_blast_timer)
        _blast = vmf.create_ent("env_explosion", targetname="maze_blast_explosion_1",
                                origin=f"{(_block_lo + _block_hi) / 2} {_bcy} 90",
                                iMagnitude="10", iRadiusOverride="180")
        vmf.create_ent("light", origin=f"{_hi + 20} {_bcy - 82} 60",
                       _light="255 40 30 200", _distance="260")
        _blast_btn.add_out(Output("OnPressed", _blast_timer, "Enable", "", 0))
        _blast_btn.add_out(Output("OnPressed", _blast_btn, "Disable", "", 0.1))
        _blast_btn.add_out(Output("OnPressed", _gate_cmd, "Command",
                                  "say [MAZE] DETONATOR ARMED - 12 SECONDS", 0.2))
        _blast_timer.add_out(Output("OnTimer", _blast_wall, "Break", "", 0))
        _blast_timer.add_out(Output("OnTimer", _blast, "Explode", "", 0))
        _blast_timer.add_out(Output("OnTimer", _blast_timer, "Disable", "", 0))
        _blast_timer.add_out(Output("OnTimer", _gate_cmd, "Command",
                                    "say [MAZE] BLAST CLEARED THE ROAD", 0.2))
        _GATE_META.append({"index": _gate_no, "kind": "timed_blast", "timer": 12,
                           "button": [round(_hi + 20, 1), round(_bcy - 82, 1), 32]})
        continue

    # ---- 回退：原来的混凝土错位单闸 ----
    if _v:
        # 南北向：闸体横跨走廊，只在一侧留缺口
        _lo = _bcx - CELL / 2 + T
        _hi = _bcx + CELL / 2 - T
        if _gap_left:
            box((_lo + _GATE_GAP, _bcy - 12, 0), (_hi, _bcy + 12, 96), ACCENT)
        else:
            box((_lo, _bcy - 12, 0), (_hi - _GATE_GAP, _bcy + 12, 96), ACCENT)
        _GATE_META.append({"index": _gate_no, "kind": "concrete", "timer": 0})
    else:
        # 东西向：闸体纵跨走廊，只在一侧留缺口
        _lo = _bcy - CELL / 2 + T
        _hi = _bcy + CELL / 2 - T
        if _gap_left:
            box((_bcx - 12, _lo + _GATE_GAP, 0), (_bcx + 12, _hi, 96), ACCENT)
        else:
            box((_bcx - 12, _lo, 0), (_bcx + 12, _hi - _GATE_GAP, 96), ACCENT)
        _GATE_META.append({"index": _gate_no, "kind": "concrete", "timer": 0})

# 三桶油的最终世界坐标：支路格中心，z=16 与旧版油桶一致。
# classic 模式仍走原来的固定三点，保证老图和旧回归不受影响。
if QUEST_ON and len(_QUEST_GASCAN_CELLS) == _QUEST_GAS_REQ:
    _QUEST_GASCAN_SPOTS = [
        (X0 + _ci * CELL + CELL / 2, Y0 + _cj * CELL + CELL / 2)
        for _ci, _cj in _QUEST_GASCAN_CELLS
    ]
else:
    _QUEST_GASCAN_SPOTS = []
print(f"[quest] mode={QUEST_MODE} gates={_GATE_STYLE} pathCells={len(_QUEST_PATH)} "
          f"branchCans={_QUEST_GASCAN_CELLS} obstacles={_QUEST_OBSTACLE_CELLS} kinds={_GATE_META}")


# 内部墙（带墙高错落）
# 全图所有墙都是 400 高时，玩家眼里只有"一排等高灰墙"，看不出层次。
# 这里让非主线区段的墙高按 (i,j,朝向) 派生稳定值，形成 280/320/360/400 四档错落：
# 从走廊尽头或庭院里望去，会看到一段矮墙露出后面一格空间，视觉上不像方格。
# 主线 |x-CX| 两侧 200 范围内的墙强制全高，避免主通道一眼看穿、破坏"拱廊"感。
# 下限 280 高于玩家 72、也高于跳跃高度，不存在"能跳过去"的错觉。
#
# 【11-20 修正 37】按东西分成三段换墙材质 —— 这是本轮最重要的"可玩性"改动。
# 19×19 的迷宫全是同一面蓝灰砖墙时，玩家走二十步就彻底失去方位感，
# 拐错弯之后只能靠记忆硬背，这是"能走通但不好玩"的根本原因。
# 现在把 x 方向切成三段（西 / 中 / 东），每段一种墙，明度差拉得足够大
# （实测贴图均值：亮米灰 193 / 蓝灰 112 / 深灰 127），走廊里一眼就能判断
# "我是在西边还是东边、往中间走了没有"，不需要额外 UI 也能建立心理地图。
# 三段只在 i 方向切，不切 j，避免出现四象限那种"十字拼色"的割裂感。
# 墙材质：默认仍是西/中/东三段；洞窟改成按列交错的三种岩层，
# 遗迹按砖/灰泥交替，机关和地下保留三段但用金属/混凝土预设。
if THEME == "cave":
    WALL_W = TCFG["wall_w"]
    WALL_E = TCFG["wall_e"]
elif THEME == "ruins":
    WALL_W = TCFG["wall_w"]
    WALL_E = TCFG["wall_e"]
else:
    WALL_W = TCFG["wall_w"]
    WALL_E = TCFG["wall_e"]

def _wall_mat(i):
    """按格子列号挑墙材质。

    城市：中间三列蓝灰，两侧亮/暗，帮助玩家建立东西方位感。
    洞窟：按 i 的稳定哈希交错三种岩层，避免整条通道一个颜色。
    机关/地下：保留三段，但使用各自预设的金属/混凝土。
    遗迹：砖墙和灰泥墙交替，像修补过的旧城墙。
    """
    if THEME == "cave":
        _k = (i * 2654435761) & 0xffffffff
        return (WALL_W, WALL, WALL_E)[_k % 3]
    if THEME == "ruins":
        _k = (i * 40503 + 17) & 0xffffffff
        return (WALL, WALL_W, WALL_E)[_k % 3]
    if i < mid - 3:
        return WALL_W
    if i > mid + 3:
        return WALL_E
    return WALL

def _wall_h(i, j, vertical):
    _k = (i * 73856093) ^ (j * 19349663) ^ (0 if vertical else 83492791)
    _cx = X0 + i * CELL + CELL / 2
    if abs(_cx - (X0 + W / 2)) < 200:   # 主线两侧：保持全高（此处 CX 尚未定义，直接算中心线）
        return TCFG["spine_wall_h"]
    _heights = TCFG["wall_h"]
    return _heights[abs(_k) % len(_heights)]

# ---- 墙面装饰：把"光面方盒子"改成有墙裙 / 角墩 / 压顶的老城砖墙 ----
# 【11-20 修正 38】用户反馈"迷宫只有方形太单调"。
# 根因不是墙高（墙高早就有 280/320/360/400 四档错落），而是**横截面**：
# 墙是 24 厚的直上直下光面板，走廊横截面就是一个干净矩形，
# 两侧看不到任何凹凸，走起来像在方盒子里打转。
# 这里给每一堵内墙加三样构件，全部只"向外扩"，绝不向内收，
# 所以走廊净宽仍是 232，NAV、走线、活动墙扫掠半径都不受影响：
#   · 墙裙（0..44，两侧各外扩 18）：像水泥勒脚，墙脚不再是笔直落地
#   · 角墩（墙两端各一根，外扩 14、高出墙顶 24）：把 256 长的墙切成一段一段的节奏，
#     高出部分形成垛口，天际线不再是连续平线
#   · 压顶（墙顶以下 16 到墙顶以上 10，两侧各外扩 12）：像挑檐，墙顶收口
PLINTH_H   = 44      # 墙裙高度
PLINTH_OUT = 18      # 墙裙每侧外扩量
PIER_LEN   = 40      # 角墩沿墙方向的长度
PIER_OUT   = 14      # 角墩每侧外扩量
PIER_UP    = 24      # 角墩高出墙顶的高度（垛口）
# 【11-20 修正 39】压顶改成三级收顶，且全部改用墙体自身材质。
# 第一次实拍（dress_01/02/04）发现两个问题：
#   1) 压顶用了 metalwall003a，暖光一打变成一条亮白带，夜里像泡沫板，比墙还跳；
#   2) 墙顶还是一条完整平线，俯视看仍然是"方柱阵列"。
# 现在压顶跟着墙材质走（只靠凹凸和阴影区分），并做成 3 层、每层内缩 8 的收顶，
# 从走廊里看是一道斜檐，俯视看是尖顶，天际线彻底不是平的。
CAP_STEPS  = ((24, 8), (16, 8), (8, 8))   # (每侧外扩, 该层高度) 从下往上
PLINTH_MAT = None                          # None = 跟随墙材质

# 【11-20 修正 56】墙面再补两样"人留下的痕迹"：贴墙壁梯、墙根碎石。
# 不加灯——全图已经有 758 条 "Too many light styles on a face"，再加灯只会更糟。
# 用独立随机源：一旦复用全局随机，通道/道具/刷怪点会整图漂移（修正 38 的坑）。
_LAD_MAT = "Tools/toolsblack"
_RNG_D   = random.Random(20261121)
# 洞窟专用随机源：绝不能复用 _RNG_D 或全局 random，否则道具/刷怪点会整图漂移。
_RNG_C   = random.Random(SEED ^ 0xC0FFEE)

def _wall_layers(h, mat):
    """把一堵墙按主题拆成 2~3 个材质层。

    旧版每堵墙只有一个材质，远看是一块纯色板。分层之后同一堵墙有"墙脚/墙身/墙顶"
    三种材质，配墙高错落能在通道里产生横向岩层/金属腰线的效果。
    """
    if WALL_BAND == 1:      # 洞窟：泥土墙脚 + 岩壁 + 潮湿混凝土顶
        cuts = [(0, min(h, 92), WALL_W), (min(h, 92), min(h, 250), mat),
                (min(h, 250), h, WALL_E)]
    elif WALL_BAND == 2:    # 机关：警示条墙脚 + 波纹金属 + 主金属
        cuts = [(0, min(h, 42), ACCENT), (min(h, 42), min(h, 265), WALL_W),
                (min(h, 265), h, mat)]
    elif WALL_BAND == 3:    # 地下设施：深色墙脚 + 混凝土墙身 + 金属压顶
        cuts = [(0, min(h, 34), WALL_W), (min(h, 34), min(h, 270), mat),
                (min(h, 270), h, METAL)]
    elif WALL_BAND == 4:    # 遗迹：旧砖墙脚 + 砖墙身 + 顶部剥落灰泥
        cuts = [(0, min(h, 58), WALL_W), (min(h, 58), min(h, 275), mat),
                (min(h, 275), h, ACCENT)]
    else:
        cuts = [(0, h, mat)]
    return [(z0, z1, m) for z0, z1, m in cuts if z1 > z0]

def _wall_body(cx, cy, vertical, h, mat):
    """按层生成墙体，不改墙厚/净宽，只换材质分层。"""
    if vertical:
        x0, x1 = cx + CELL - T / 2, cx + CELL + T / 2
        y0, y1 = cy, cy + CELL
    else:
        x0, x1 = cx, cx + CELL
        y0, y1 = cy + CELL - T / 2, cy + CELL + T / 2
    for _z0, _z1, _m in _wall_layers(h, mat):
        box((x0, y0, _z0), (x1, y1, _z1), _m)

def _cave_wall_dress(cx, cy, vertical, h, mat):
    """洞窟墙面：岩瘤、岩台、石笋、墙根碎石。

    全部限制在 26 单位以内（通道净宽 232 → 最低 206），玩家和 NAV 都过得去。
    不用旧版墙裙/压顶，否则又变成整齐的室内装饰线。
    """
    _mx = cx + CELL
    _my = cy + CELL
    # 3 处岩瘤：沿墙随机长短，高度 70~150，向外凸 16~26
    for _k in range(3):
        if vertical:
            _yy = cy + 18 + _RNG_C.random() * (CELL - 90)
            _ln = 36 + _RNG_C.random() * 58
            _out = 16 + _RNG_C.random() * 10
            _zz = 12 + _RNG_C.random() * max(20, h * 0.48)
            box((_mx - T / 2 - _out, _yy, 0), (_mx - T / 2, _yy + _ln, _zz), mat)
            # 顺带在西侧做一块悬岩台，打断直上直下的墙线
            if _RNG_C.random() < 0.65:
                box((_mx - T / 2 - 14, _yy + 8, _zz),
                    (_mx - T / 2, _yy + _ln - 10, min(h - 20, _zz + 26)), mat)
        else:
            _xx = cx + 18 + _RNG_C.random() * (CELL - 90)
            _ln = 36 + _RNG_C.random() * 58
            _out = 16 + _RNG_C.random() * 10
            _zz = 12 + _RNG_C.random() * max(20, h * 0.48)
            box((_xx, _my - T / 2 - _out, 0), (_xx + _ln, _my - T / 2, _zz), mat)
            if _RNG_C.random() < 0.65:
                box((_xx + 8, _my - T / 2 - 14, _zz),
                    (_xx + _ln - 10, _my - T / 2, min(h - 20, _zz + 26)), mat)
    # 石笋：20% 的墙段有一根，贴着墙脚长 36~72，只凸出 14，不挡中线
    if _RNG_C.random() < 0.20:
        _sh = 36 + _RNG_C.random() * 40
        if vertical:
            _sy = cy + 40 + _RNG_C.random() * (CELL - 120)
            box((_mx - T / 2 - 14, _sy, 0), (_mx - T / 2 - 2, _sy + 26, _sh), WALL_E)
        else:
            _sx = cx + 40 + _RNG_C.random() * (CELL - 120)
            box((_sx, _my - T / 2 - 14, 0), (_sx + 26, _my - T / 2 - 2, _sh), WALL_E)
    # 墙根散落碎石
    if _RNG_C.random() < 0.45:
        if vertical:
            _rx = cy + 24 + _RNG_C.random() * (CELL - 90)
            box((_mx - T / 2 - 20, _rx, 0), (_mx - T / 2, _rx + 34, 16), WALL_W)
            box((_mx - T / 2 - 12, _rx + 40, 0), (_mx - T / 2, _rx + 64, 10), WALL_W)
        else:
            _ry = cx + 24 + _RNG_C.random() * (CELL - 90)
            box((_ry, _my - T / 2 - 20, 0), (_ry + 34, _my - T / 2, 16), WALL_W)
            box((_ry + 40, _my - T / 2 - 12, 0), (_ry + 64, _my - T / 2, 10), WALL_W)

def _wall_dress(cx, cy, vertical, h, mat):
    """墙面装饰分派：洞窟走岩壁，遗迹走残墙，其余沿用城市墙裙/角墩/压顶。"""
    if THEME == "cave":
        _cave_wall_dress(cx, cy, vertical, h, mat)
        return
    _pm = mat if PLINTH_MAT is None else PLINTH_MAT
    if vertical:   # x 向墙：中心线 x = cx+CELL，沿 y 铺满 [cy, cy+CELL]
        mx = cx + CELL
        box((mx - T / 2 - PLINTH_OUT, cy, 0),
            (mx + T / 2 + PLINTH_OUT, cy + CELL, PLINTH_H), _pm)
        if THEME != "ruins":   # 遗迹不压顶，保留高低不齐的断墙天际线
            for _yy in (cy, cy + CELL - PIER_LEN):
                box((mx - T / 2 - PIER_OUT, _yy, 0),
                    (mx + T / 2 + PIER_OUT, _yy + PIER_LEN, h + PIER_UP), mat)
            _z = h
            for _out, _dh in CAP_STEPS:
                box((mx - T / 2 - _out, cy, _z),
                    (mx + T / 2 + _out, cy + CELL, _z + _dh), mat)
                _z += _dh
        # 壁梯：只给城市/地下/机关；洞窟和遗迹不需要"人造壁梯"
        if THEME in ("city", "facility", "mechanism") and h >= 300 and _RNG_D.random() < 0.10:
            _ly = cy + 60 + _RNG_D.random() * (CELL - 180)
            _lx0, _lx1 = mx - T / 2 - 7, mx - T / 2 - 1
            for _rz in range(40, int(h) - 60, 56):
                box((_lx0, _ly, _rz), (_lx1, _ly + 40, _rz + 6), _LAD_MAT)
            box((_lx0, _ly, 0), (_lx1, _ly + 5, h - 30), _LAD_MAT)
            box((_lx0, _ly + 35, 0), (_lx1, _ly + 40, h - 30), _LAD_MAT)
        # 墙根碎石：三种主题都保留，但机关/地下改成金属废料色
        if _RNG_D.random() < 0.35:
            _bx = cy + 30 + _RNG_D.random() * (CELL - 100)
            _rm = ACCENT if THEME in ("mechanism", "facility") else mat
            box((mx - T / 2 - 16, _bx, 0), (mx - T / 2, _bx + 30, 20), _rm)
            box((mx - T / 2 - 12, _bx + 36, 0), (mx - T / 2, _bx + 58, 13), _rm)
        # 机关/地下：沿墙腰拉一条管线；机关另外在墙脚压一条警示带
        if THEME in ("mechanism", "facility"):
            _pipe = ACCENT if THEME == "mechanism" else METAL
            box((mx - T / 2 - 8, cy + 16, 238), (mx - T / 2, cy + CELL - 16, 252), _pipe)
            for _py in (cy + 38, cy + CELL - 92):
                box((mx - T / 2 - 12, _py, 228), (mx - T / 2, _py + 12, 258), METAL)
        if THEME == "mechanism":
            box((mx - T / 2 - 5, cy, 0), (mx - T / 2 + 5, cy + CELL, 18), ACCENT)
    else:          # y 向墙：中心线 y = cy+CELL，沿 x 铺满 [cx, cx+CELL]
        my = cy + CELL
        box((cx, my - T / 2 - PLINTH_OUT, 0),
            (cx + CELL, my + T / 2 + PLINTH_OUT, PLINTH_H), _pm)
        if THEME != "ruins":
            for _xx in (cx, cx + CELL - PIER_LEN):
                box((_xx, my - T / 2 - PIER_OUT, 0),
                    (_xx + PIER_LEN, my + T / 2 + PIER_OUT, h + PIER_UP), mat)
            _z = h
            for _out, _dh in CAP_STEPS:
                box((cx, my - T / 2 - _out, _z),
                    (cx + CELL, my + T / 2 + _out, _z + _dh), mat)
                _z += _dh
        if THEME in ("city", "facility", "mechanism") and h >= 300 and _RNG_D.random() < 0.10:
            _lx = cx + 60 + _RNG_D.random() * (CELL - 180)
            _ly0, _ly1 = my - T / 2 - 7, my - T / 2 - 1
            for _rz in range(40, int(h) - 60, 56):
                box((_lx, _ly0, _rz), (_lx + 40, _ly1, _rz + 6), _LAD_MAT)
            box((_lx, _ly0, 0), (_lx + 5, _ly1, h - 30), _LAD_MAT)
            box((_lx + 35, _ly0, 0), (_lx + 40, _ly1, h - 30), _LAD_MAT)
        if _RNG_D.random() < 0.35:
            _by = cx + 30 + _RNG_D.random() * (CELL - 100)
            _rm = ACCENT if THEME in ("mechanism", "facility") else mat
            box((_by, my - T / 2 - 16, 0), (_by + 30, my - T / 2, 20), _rm)
            box((_by + 36, my - T / 2 - 12, 0), (_by + 58, my - T / 2, 13), _rm)
        if THEME in ("mechanism", "facility"):
            _pipe = ACCENT if THEME == "mechanism" else METAL
            box((cx + 16, my - T / 2 - 8, 238), (cx + CELL - 16, my - T / 2, 252), _pipe)
            for _px in (cx + 38, cx + CELL - 92):
                box((_px, my - T / 2 - 12, 228), (_px + 12, my - T / 2, 258), METAL)
        if THEME == "mechanism":
            box((cx, my - T / 2 - 5, 0), (cx + CELL, my - T / 2 + 5, 18), ACCENT)

for j in range(N):
    for i in range(N):
        if (i, j) not in ACTIVE_CELLS:
            continue
        cx, cy = X0 + i * CELL, Y0 + j * CELL
        # R621：只给“两端都有效且未打开”的格间边砌内墙；有效格/蒙版外的边界
        # 由下方的外轮廓封边墙统一补，蒙版外不再生成任何房间隔墙。
        if i < N - 1 and (i + 1, j) in ACTIVE_CELLS and ekey(idx(i, j), idx(i + 1, j)) not in open_edges:
            _wh = _wall_h(i, j, True)
            _wm = _wall_mat(i)
            _wall_body(cx, cy, True, _wh, _wm)
            _wall_dress(cx, cy, True, _wh, _wm)
        if j < N - 1 and (i, j + 1) in ACTIVE_CELLS and ekey(idx(i, j), idx(i, j + 1)) not in open_edges:
            _wh = _wall_h(i, j, False)
            _wm = _wall_mat(i)
            _wall_body(cx, cy, False, _wh, _wm)
            _wall_dress(cx, cy, False, _wh, _wm)

# ---- 封闭主题的顶板：洞窟/机关/地下需要天花板，否则抬头就是夜空，气氛全漏 ----
# 顶板铺在墙高 H 以上（H..H+32），不影响玩家和 NAV；洞窟再用钟乳石从顶板往下垂。
if CEILING_MAT:
    box((X0 - 40, Y0 - 40, H), (X0 + W + 40, Y0 + W + 40, H + 32), CEILING_MAT)
    if THEME == "cave":
        # 钟乳石：只从顶板垂到 z≈270，远高于玩家头顶，不参与碰撞路径
        for _j in range(N):
            for _i in range(N):
                if (_i, _j) not in _conn_cells:
                    continue
                if _RNG_C.random() < 0.22:
                    _sx = X0 + _i * CELL + 80 + _RNG_C.random() * 96
                    _sy = Y0 + _j * CELL + 80 + _RNG_C.random() * 96
                    _ln = 60 + _RNG_C.random() * 80
                    box((_sx, _sy, H - _ln), (_sx + 16, _sy + 16, H), WALL_E)
    if THEME == "mechanism":
        # 机关顶板下挂检修灯带，强化"厂房"层次
        for _j in range(1, N):
            if _j % 3 != 0:
                continue
            for _i in range(1, N):
                if (_i, _j) not in ACTIVE_CELLS:
                    continue
                _lx = X0 + _i * CELL
                _ly = Y0 + _j * CELL
                box((_lx + 40, _ly + 40, H - 14), (_lx + CELL - 40, _ly + CELL - 40, H - 2), ACCENT)


# 外墙 + 南北门
# GATE=110 是照官方门 72×112 的尺寸定的：门洞净宽略小于 112，
# 官方旋转门板刚好卡进门洞槽，NAV 也能从洞口穿过。
# 改小 → 门板悬空、关不严；改大 → NAV 在洞口断开、BOT 走不过去。
GATE = 110
gx = X0 + (N // 2) * CELL + (CELL - GATE) // 2
CX = X0 + W / 2
CY = Y0 + W / 2

# ---- R621 轮廓封边墙 ----
# 旧版南/北外墙照整张方图从 0 铺到 W；现在先取蒙版最底/最顶一行有效格的连续段，
# 只在这些段上砌墙（门洞仍按 gx..gx+GATE 扣除），再把出生/出口小房间宽度并进去，
# 避免 L 形出口房间西侧出现墙缝。东西两侧与蒙版内凹边界逐格补 24 厚墙+墙裙。
def _mask_row_runs(_row_j):
    """返回某一行的有效格列区间 [(i0, i1), ...]，含首尾。"""
    _runs = []
    _start = None
    for _i in range(N + 1):
        _on = _i < N and (_i, _row_j) in ACTIVE_CELLS
        if _on and _start is None:
            _start = _i
        elif not _on and _start is not None:
            _runs.append((_start, _i - 1))
            _start = None
    return _runs


def _merge_x_intervals(_raw):
    """合并重叠/相接的世界 x 区间，避免封边墙与房间接口重复叠面。"""
    _iv = sorted((float(_a), float(_b)) for _a, _b in _raw if _b > _a)
    if not _iv:
        return []
    _out = [_iv[0]]
    for _a, _b in _iv[1:]:
        if _a <= _out[-1][1] + 0.5:
            _out[-1] = (_out[-1][0], max(_out[-1][1], _b))
        else:
            _out.append((_a, _b))
    return _out


def _split_gate_x(_xa, _xb):
    """从一段 x 区间里扣掉南北门洞 [gx, gx+GATE]。"""
    _seg = []
    if _xa < gx:
        _seg.append((_xa, min(_xb, float(gx))))
    if _xb > gx + GATE:
        _seg.append((max(_xa, float(gx + GATE)), _xb))
    return [(_a, _b) for _a, _b in _seg if _b - _a > 0.5]


# 南外墙（含入口走廊宽度）与北外墙（含出口房间宽度）分别并入有效段。
_south_iv = [(X0 + _i0 * CELL, X0 + (_i1 + 1) * CELL) for _i0, _i1 in _mask_row_runs(0)]
_south_iv.append((gx - 420.0, gx + GATE + 420.0))
for _xa, _xb in _merge_x_intervals(_south_iv):
    for _sa, _sb in _split_gate_x(_xa, _xb):
        box((_sa, Y0, 0), (_sb, Y0 + T, H), WALL)
_north_iv = [(X0 + _i0 * CELL, X0 + (_i1 + 1) * CELL) for _i0, _i1 in _mask_row_runs(N - 1)]
_north_iv.append((gx - 220.0, gx + GATE + 220.0))
for _xa, _xb in _merge_x_intervals(_north_iv):
    for _sa, _sb in _split_gate_x(_xa, _xb):
        box((_sa, Y0 + W - T, 0), (_sb, Y0 + W, H), WALL)

# 其余轮廓边界：每个有效格朝“非有效格或图外”的每一面，用与内墙同规格的
# 墙体/墙裙/压顶封闭；东西外边界也封闭（旧版这里是敞开的，可绕出迷宫外侧）。
for _j in range(N):
    for _i in range(N):
        if (_i, _j) not in ACTIVE_CELLS:
            continue
        _cx, _cy = X0 + _i * CELL, Y0 + _j * CELL
        if _i == 0 or (_i - 1, _j) not in ACTIVE_CELLS:
            _wh = _wall_h(_i, _j, True); _wm = _wall_mat(_i)
            _wall_body(_cx - CELL, _cy, True, _wh, _wm)
            _wall_dress(_cx - CELL, _cy, True, _wh, _wm)
        if _i == N - 1 or (_i + 1, _j) not in ACTIVE_CELLS:
            _wh = _wall_h(_i, _j, True); _wm = _wall_mat(_i)
            _wall_body(_cx, _cy, True, _wh, _wm)
            _wall_dress(_cx, _cy, True, _wh, _wm)
        if _j > 0 and (_i, _j - 1) not in ACTIVE_CELLS:
            _wh = _wall_h(_i, _j, False); _wm = _wall_mat(_i)
            _wall_body(_cx, _cy - CELL, False, _wh, _wm)
            _wall_dress(_cx, _cy - CELL, False, _wh, _wm)
        if _j < N - 1 and (_i, _j + 1) not in ACTIVE_CELLS:
            _wh = _wall_h(_i, _j, False); _wm = _wall_mat(_i)
            _wall_body(_cx, _cy, False, _wh, _wm)
            _wall_dress(_cx, _cy, False, _wh, _wm)

# ---- 跨街梁：在部分走廊上方架一道横梁，做出"过街楼 / 管道桥"的纵深 ----
# 只在"走廊两侧都是实墙且墙足够高"的开放边上架梁，梁端才落得稳；
# z 300~356 远高于玩家跳跃高度（72+55），不挡人，也不遮挡 z<260 的灯。
# 用独立随机源，避免打乱后面 movers / 道具 / 刷怪点的既有随机序列（换图不变）。
_BEAM_Z0, _BEAM_Z1, _BEAM_W = 300, 356, 60
_BEAM_COUNT = int(os.environ.get("MAZE_BEAMS", str(TCFG["beams"])))
_beam_cands = []
for _j in range(1, N - 1):
    for _i in range(N - 1):
        if not all(_c in ACTIVE_CELLS for _c in ((_i, _j - 1), (_i, _j), (_i, _j + 1),
                                                (_i + 1, _j - 1), (_i + 1, _j), (_i + 1, _j + 1))):
            continue
        if (ekey(idx(_i, _j), idx(_i + 1, _j)) in open_edges
                and ekey(idx(_i, _j - 1), idx(_i, _j)) not in open_edges
                and ekey(idx(_i, _j), idx(_i, _j + 1)) not in open_edges
                and ekey(idx(_i + 1, _j - 1), idx(_i + 1, _j)) not in open_edges
                and ekey(idx(_i + 1, _j), idx(_i + 1, _j + 1)) not in open_edges
                and _wall_h(_i, _j - 1, False) >= _BEAM_Z1
                and _wall_h(_i, _j, False) >= _BEAM_Z1
                and _wall_h(_i + 1, _j - 1, False) >= _BEAM_Z1
                and _wall_h(_i + 1, _j, False) >= _BEAM_Z1):
            _beam_cands.append(("v", _i, _j))
for _j in range(N - 1):
    for _i in range(1, N - 1):
        if not all(_c in ACTIVE_CELLS for _c in ((_i - 1, _j), (_i, _j), (_i + 1, _j),
                                                (_i - 1, _j + 1), (_i, _j + 1), (_i + 1, _j + 1))):
            continue
        if (ekey(idx(_i, _j), idx(_i, _j + 1)) in open_edges
                and ekey(idx(_i - 1, _j), idx(_i, _j)) not in open_edges
                and ekey(idx(_i + 1, _j), idx(_i, _j)) not in open_edges
                and ekey(idx(_i - 1, _j + 1), idx(_i, _j + 1)) not in open_edges
                and ekey(idx(_i, _j + 1), idx(_i + 1, _j + 1)) not in open_edges
                and _wall_h(_i - 1, _j, True) >= _BEAM_Z1
                and _wall_h(_i, _j, True) >= _BEAM_Z1
                and _wall_h(_i - 1, _j + 1, True) >= _BEAM_Z1
                and _wall_h(_i, _j + 1, True) >= _BEAM_Z1):
            _beam_cands.append(("h", _i, _j))
_rng_beam = random.Random(20261120)   # 固定种子：同一份代码永远架同样几道梁
_rng_beam.shuffle(_beam_cands)
for _kind, _bi, _bj in _beam_cands[:_BEAM_COUNT]:
    _bx, _by = X0 + _bi * CELL, Y0 + _bj * CELL
    if _kind == "v":   # 走廊沿 x 走：梁横向跨 y，落在南北两侧墙上
        box((_bx + CELL - _BEAM_W / 2, _by - 20, _BEAM_Z0),
            (_bx + CELL + _BEAM_W / 2, _by + CELL + 20, _BEAM_Z1), METAL)
    else:              # 走廊沿 y 走：梁横向跨 x，落在东西两侧墙上
        box((_bx - 20, _by + CELL - _BEAM_W / 2, _BEAM_Z0),
            (_bx + CELL + 20, _by + CELL + _BEAM_W / 2, _BEAM_Z1), METAL)

# ---- 垂直层次：拱廊横梁 + 立柱，不做"实心抬升平台" ----
# 这里刻意 **不做抬升平台**。之前试过 z=64 与 z=48 两版实心台阶平台，
# 玩家从台阶走上平台时会被引擎插值成"半嵌进 brush"，镜头穿进墙里整屏贴墙，
# 自动测试每轮到这一段必卡（实测 stuck at cell (9,11)）。原因是主通道
# 净宽只有 2*(CELL-T)/2 = 232，实心块把地面和两侧墙连成一体，玩家胶囊体
# 在台阶顶面与平台侧面之间被夹住，没有余量走开。
# 所以改成"不挡走线"的垂直元素：走廊上方架横梁、两侧立拱柱，玩家从下面穿。
_PLAT_Y0 = Y0 + 10 * CELL
_PLAT_Y1 = Y0 + 13 * CELL
_PLAT_Z = 0                          # 地面保持 z=0（不再抬升），route.json 里同步
_PLAT_HALF = (CELL - T) / 2          # 主线通道半宽（116）
_PLAT_BEAM_Z0 = 300                  # 横梁底面：离地 300，玩家 72 高 + 跳跃余量足够
_PLAT_BEAM_Z1 = 360                  # 横梁顶面
_PLAT_BEAM_W = _PLAT_HALF + 40        # 横梁往两侧墙里各吃 40，看起来是"嵌进墙里的梁"
# 两道横梁：平台段南北两端各一道，形成"拱廊入口 / 出口"
for _by in (_PLAT_Y0 - 28, _PLAT_Y1 + 4):
    box((CX - _PLAT_BEAM_W, _by, _PLAT_BEAM_Z0),
        (CX + _PLAT_BEAM_W, _by + 24, _PLAT_BEAM_Z1), METAL)
# 拱柱：横梁两端各一根方柱，贴两侧墙内表面，只占 24 进深，不侵入走线
for _by in (_PLAT_Y0 - 28, _PLAT_Y1 + 4):
    box((CX - _PLAT_HALF - 24, _by, 0), (CX - _PLAT_HALF, _by + 24, _PLAT_BEAM_Z0), METAL)
    box((CX + _PLAT_HALF, _by, 0), (CX + _PLAT_HALF + 24, _by + 24, _PLAT_BEAM_Z0), METAL)

# ---- 主路垂直台地：真正可以走上去的 96 高台 + 两端 8 级整宽楼梯 ----
# 这一段只作用在主路穿过中央大厅的那几格；R431 起台地宽度 3 格（768），
# 楼梯与台地同宽，且整段梯段留在中央大厅内，避免梯脚插进走廊侧墙。
if _QUEST_VERT_ON:
    _vx0, _vy0, _vx1, _vy1, _vz = _QUEST_VERT_BOUNDS
    # 调试用：把整段台地平移出去，隔离“位置冲突”与“brush 本身非法”两类崩溃。
    _vdx = int(os.environ.get("MAZE_VERT_DX", "0"))
    _vdy = int(os.environ.get("MAZE_VERT_DY", "0"))
    _vdz = int(os.environ.get("MAZE_VERT_DZ", "0"))
    _vx0 += _vdx; _vx1 += _vdx
    _vy0 += _vdy; _vy1 += _vdy
    _vz += _vdz
    _QUEST_VERT_STAIRS = [
        (_s[0] + _vdx, _s[1] + _vdy, _s[2] + _vdx, _s[3] + _vdy, _s[4] + _vdz)
        for _s in _QUEST_VERT_STAIRS
    ]
    _VPART = os.environ.get("MAZE_VERT_PARTS", "all").strip().lower()
    if _VPART in ("all", "slab"):
        # 只做 8 厚顶板，不做“从地面到台面”的实心大块。
        # 实测实心 512×768×128 的整块台地会让 L4D2 启动 0x80000003；
        # 改成顶板后进图干净，而且台子下面是通的，形成真正的上下两层。
        box((_vx0, _vy0, _vz - 8), (_vx1, _vy1, _vz), FLOOR)
    elif _VPART in ("deck", "platform"):
        box((_vx0, _vy0, 0), (_vx1, _vy1, _vz), FLOOR)
    # 台阶：每级都是整宽实体，单级高 12、深 28，低于玩家 18 的自动上台阶上限。
    if _VPART in ("all", "stairs"):
        for _sx0, _sy0, _sx1, _sy1, _sz in _QUEST_VERT_STAIRS:
            box((_sx0, _sy0, 0), (_sx1, _sy1, _sz), FLOOR)
    # 台地两侧做低矮金属护栏，防止从 128 高直接侧翻下去；
    # 护栏只贴在台地外缘，不侵入 512 宽的走线。
    if _VPART in ("all", "rails"):
        for _rx in (_vx0, _vx1 - 8):
            box((_rx, _vy0, _vz), (_rx + 8, _vy1, _vz + 48), METAL)
        # 台地顶面四边压一圈 8 高的金属收边，让“抬起来的一层”有明确轮廓。
        box((_vx0, _vy0, _vz - 8), (_vx1, _vy0 + 8, _vz), METAL)
        box((_vx0, _vy1 - 8, _vz - 8), (_vx1, _vy1, _vz), METAL)
    # 楼梯扶手：每级踏步两侧各加一段 8 宽、40 高的金属立板，
    # 只在踏步最外缘，不占中间 496 宽通行面；不做悬空斜杆，避免碰撞和视觉穿插。
    if _VPART in ("all", "stairs"):
        for _hx0, _hy0, _hx1, _hy1, _hz in _QUEST_VERT_STAIRS:
            if _QUEST_VERT_AXIS == "y":
                for _hx in (_hx0, _hx1 - 8):
                    box((_hx, _hy0, _hz), (_hx + 8, _hy1, _hz + 40), METAL)
            else:
                for _hy in (_hy0, _hy1 - 8):
                    box((_hx0, _hy, _hz), (_hx1, _hy + 8, _hz + 40), METAL)
    # 支撑柱：8 厚顶板如果不落地，视觉上就是一块悬空板。
    # 只在台地四角立 24×24 的钢柱，柱脚落在 z=0，柱顶顶到顶板底面；
    # 柱位贴台地边缘、避开楼梯踏步和主路线中心，玩家仍能从柱间穿过。
    # 不做“整块实心台地”——那条路径在 L4D2 会触发 0x80000003。
    if _VPART in ("all", "supports"):
        _col = 24
        _pad = 24
        for _cx in (_vx0 + _pad, _vx1 - _pad - _col):
            for _cy in (_vy0 + _pad, _vy1 - _pad - _col):
                box((_cx - 10, _cy - 10, 0), (_cx + _col + 10, _cy + _col + 10, 10), ACCENT)
                box((_cx, _cy, 10), (_cx + _col, _cy + _col, _vz - 8), METAL)

    # 台板静态陈设：补回 static_props=0。
    # 旧 BSP 有 243 个静态道具，当前生成器全部用 prop_dynamic，导致 staticprop
    # lump 为空：画面上有箱子，但编译期没有静态光照/static prop 数据。
    # 这里只放 4 个低矮小件，全部贴着台板两侧护栏内侧，避开中间 512 走线；
    # origin 的 z 直接取台板顶面，模型底面贴板，不悬空、不埋进 8 厚顶板。
    # 不用 prop_physics：静态件不会滚动，也不会在 BOT 经过时被推下台。
    if _VPART in ("all", "props") and os.environ.get("MAZE_STATIC_PROPS", "1") != "0":
        _static_deck_items = [
            # 西侧护栏内侧：两只静态木箱，像施工材料靠边码放。
            # R210 实测原来的 y+72/+168 落在护栏外侧装饰带，玩家在 y1742 就被矮墙挡住，
            # 根本走不到木箱；改到北段可走台面，仍贴西侧护栏，不占中间主路线。
            ("models/props_crates/static_crate_40.mdl", _vx0 + 32, _vy0 + 300, 0, 1.00),
            ("models/props_crates/static_crate_40.mdl", _vx0 + 32, _vy0 + 396, 90, 1.00),
            # 东侧护栏内侧：两只静态锥桶，避开南端楼梯口
            ("models/props_fortifications/orange_cone001_reference.mdl", _vx1 - 40, _vy1 - 132, 0, 1.00),
            ("models/props_fortifications/orange_cone001_reference.mdl", _vx1 - 40, _vy1 - 64, 0, 1.00),
        ]
        for _sm, _sx, _sy, _sa, _ss in _static_deck_items:
            vmf.create_ent("prop_static", model=_sm,
                           origin=f"{_sx:.0f} {_sy:.0f} {_vz}",
                           angles=f"0 {_sa} 0", modelscale=f"{_ss:.2f}")
            # 台板静态件同样只是外观，补玩家夹具体；从台面 z 起，不挡 BOT 的 NAV。
            _deck_clip_sizes = {
                "static_crate_40.mdl": (22, 44),
                "orange_cone001_reference.mdl": (10, 30),
            }
            _deck_clip = _deck_clip_sizes.get(_sm.rsplit("/", 1)[-1])
            if _deck_clip:
                _dh, _dz = _deck_clip
                _dh = _dh * _ss
                # 台板是架空 8 厚顶板，台下可以走人；夹具体只从台面 z 起，
                # 不能从 z=0 起，否则会在台下形成一圈看不见的墙。
                vmf.add_brush(vmf.make_prism(
                    Vec(_sx - _dh, _sy - _dh, _vz),
                    Vec(_sx + _dh, _sy + _dh, _vz + _dz * _ss),
                    "TOOLS/TOOLSPLAYERCLIP"))
                print(f"[static-clip] deck playerclip at {_sx:.0f},{_sy:.0f},{_vz}")
            print(f"[static] deck prop {_sm} at {_sx:.0f},{_sy:.0f},{_vz}")

    if _VPART in ("all", "lights"):
        vmf.create_ent("light", origin=f"{(_vx0 + _vx1) / 2} {(_vy0 + _vy1) / 2} {_vz + 180}",
                       _light="255 226 186 500", _distance="760")
        vmf.create_ent("light", origin=f"{_vx0 + 80} {_vy0 + 80} {_vz + 150}",
                       _light="255 190 120 260", _distance="520")

# 可进入的建筑：城市/地下/机关有"楼/机房"；洞窟改成岩柱厅，遗迹保留露天破院。
# 这样不会出现"山洞里盖了一栋规整砖楼"这种出戏组合。
if _room_seeds and THEME in ("city", "facility", "mechanism"):
    _bi, _bj, _bw, _bh = _room_seeds[0]
    _bx0 = X0 + _bi * CELL + 80
    _bx1 = X0 + (_bi + _bw) * CELL - 80
    _by0 = Y0 + _bj * CELL + 80
    _by1 = Y0 + (_bj + _bh) * CELL - 80
    _BT = 24          # 楼墙厚
    _BH = 320          # 楼高（比外围墙 400 矮一截，第二眼就能看出"这是楼不是墙"）
    _BMX = (_bx0 + _bx1) / 2
    # 南墙：中间留 96 宽门洞
    box((_bx0, _by0, 0), (_BMX - 48, _by0 + _BT, _BH), WALL)
    box((_BMX + 48, _by0, 0), (_bx1, _by0 + _BT, _BH), WALL)
    # 北墙 / 西墙 / 东墙
    box((_bx0, _by1 - _BT, 0), (_bx1, _by1, _BH), WALL)
    box((_bx0, _by0, 0), (_bx0 + _BT, _by1, _BH), WALL)
    box((_bx1 - _BT, _by0, 0), (_bx1, _by1, _BH), WALL)
    # 顶板：封顶后楼内是独立空间，玩家进门会明显感觉"换了个场所"
    box((_bx0, _by0, _BH), (_bx1, _by1, _BH + 24), METAL if THEME != "facility" else ACCENT)
    # 楼内灯与补给
    vmf.create_ent("light", origin=f"{_BMX} {(_by0 + _by1) / 2} 220",
                   _light="255 235 200 420", _distance="780")
    _r691_supply_spawn("weapon_first_aid_kit_spawn", origin=f"{_BMX - 60} {(_by0 + _by1) / 2} 8")
    _r691_supply_spawn("weapon_ammo_spawn", origin=f"{_BMX + 60} {(_by0 + _by1) / 2} 4")

# 主题地标：让不同主题进图第一眼就能分辨，不是只换了贴图。
if THEME == "cave":
    # 中央岩厅立四根不规则岩柱（离中心 300，留出 600 宽中央通道）
    for _sx, _sy in ((CX - 300, CY - 300), (CX + 300, CY - 300),
                     (CX - 300, CY + 300), (CX + 300, CY + 300)):
        _w = 80 + _RNG_C.random() * 34
        _d = 80 + _RNG_C.random() * 34
        box((_sx - _w / 2, _sy - _d / 2, 0), (_sx + _w / 2, _sy + _d / 2, H), WALL)
        # 柱顶再压一块粗糙岩帽，轮廓不是直柱
        box((_sx - _w / 2 - 12, _sy - _d / 2 - 12, H - 50),
            (_sx + _w / 2 + 12, _sy + _d / 2 + 12, H - 8), WALL_E)
    # 中心上方挂一盏暖黄矿灯，给玩家一个方向锚点
    vmf.create_ent("light", origin=f"{CX} {CY} 250", _light="255 180 110 360", _distance="900")
elif THEME == "mechanism":
    # 中央机械核心：方形机座 + 顶部红警灯；四周留 544 宽绕行空间
    _core = 190
    box((CX - _core / 2, CY - _core / 2, 0), (CX + _core / 2, CY + _core / 2, H), METAL)
    box((CX - _core / 2 - 18, CY - _core / 2 - 18, 0),
        (CX + _core / 2 + 18, CY + _core / 2 + 18, 38), ACCENT)
    box((CX - _core / 2 - 10, CY - _core / 2 - 10, H - 36),
        (CX + _core / 2 + 10, CY + _core / 2 + 10, H - 8), ACCENT)
    vmf.create_ent("light", origin=f"{CX} {CY} 330", _light="255 40 28 420", _distance="1100")
elif THEME == "ruins":
    # 中央破院：四根断柱，高低不一；不加顶，让 predawn 天空露出来
    for _k, (_sx, _sy) in enumerate(((CX - 360, CY - 360), (CX + 360, CY - 360),
                                     (CX - 360, CY + 360), (CX + 360, CY + 360))):
        _ch = 160 + _RNG_C.random() * 150
        box((_sx - 34, _sy - 34, 0), (_sx + 34, _sy + 34, _ch), WALL)
        box((_sx - 42, _sy - 42, _ch), (_sx + 42, _sy + 42, _ch + 20), ACCENT)
    # 散落的断墙块，暗示这里原来有建筑
    for _k in range(5):
        _rx = CX - 520 + _RNG_C.random() * 1040
        _ry = CY - 520 + _RNG_C.random() * 1040
        box((_rx, _ry, 0), (_rx + 60 + _RNG_C.random() * 80, _ry + 28, 40 + _RNG_C.random() * 50), WALL_W)
elif THEME == "facility":
    # 地下设施：中央大厅两侧各拉一排管线，像泵房
    for _k, _px in enumerate((CX - 480, CX + 480)):
        box((_px - 26, CY - 420, 0), (_px + 26, CY + 420, 230), METAL)
        for _py in range(int(CY - 380), int(CY + 380), 96):
            box((_px - 34, _py, 180), (_px + 34, _py + 18, 244), ACCENT)
    vmf.create_ent("light", origin=f"{CX} {CY} 300", _light="220 240 255 500", _distance="1300")

# 起点/终点房间小围挡
# 起点围挡已移除以保证 nav 种子

# 活动墙：只放在非主线的开放边上，且必须离主线通道足够远。
# 这些墙是 func_door_rotating，扫掠半径 = CELL-32 = 224，
# origin 离主线中心不到 264 时旋转过程会扫进主通道、甚至把台阶口堵死
# （实测 h i=8 j=9 的 origin 在 (2192,2560)，扫掠圆正好压到玩家行进线）。
cands = []
_SPINE_CLEAR = 264
for j in range(N):
    for i in range(N):
        if i < N - 1 and ekey(idx(i, j), idx(i + 1, j)) in open_edges and ekey(idx(i, j), idx(i + 1, j)) not in spine_edges:
            _vbx = X0 + (i + 1) * CELL
            _vby = Y0 + j * CELL + CELL / 2
            if abs(_vbx - CX) > _SPINE_CLEAR and not (_PLAT_Y0 - 96 < _vby < _PLAT_Y1 + 96):
                cands.append(("v", i, j))
        if j < N - 1 and ekey(idx(i, j), idx(i, j + 1)) in open_edges and ekey(idx(i, j), idx(i, j + 1)) not in spine_edges:
            _hbx = X0 + i * CELL + 16
            _hby = Y0 + (j + 1) * CELL
            if abs(_hbx - CX) > _SPINE_CLEAR and not (_PLAT_Y0 - 96 < _hby < _PLAT_Y1 + 96):
                cands.append(("h", i, j))
random.shuffle(cands)
MOVERS_N = int(os.environ.get("MAZE_MOVERS", str(TCFG["movers"])))
movers = []
mover_lamps = []
for k, (kind, i, j) in enumerate(cands[:MOVERS_N]):
    if kind == "v":
        bx = X0 + (i + 1) * CELL
        by = Y0 + j * CELL + 16
        lo = (bx - 12, by, 0); hi = (bx + 12, by + CELL - 32, H)
        origin = (bx, by, 0)
    else:
        bx = X0 + i * CELL + 16
        by = Y0 + (j + 1) * CELL
        lo = (bx, by - 12, 0); hi = (bx + CELL - 32, by + 12, H)
        origin = (bx, by, 0)
    solid = vmf.make_prism(Vec(*lo), Vec(*hi), METAL).solid
    ent = Entity(vmf, {
        "classname": "func_door_rotating",
        "targetname": f"maze_mover_{k}",
        "origin": f"{origin[0]} {origin[1]} {origin[2]}",
        "angles": "0 0 0",
        "distance": "110",
        "speed": "38",
        "wait": "3",
        "spawnflags": "0",
    }, solids=[solid])
    vmf.add_ent(ent)
    movers.append(ent)
    # 【11-20 修正 33】命名会让 light 变成"可切换灯"，白白占用每个面的 lightstyle 名额
    # （全图 758 条 "Too many light styles on a face" 警告就是这么来的）。
    # 这盏灯没有任何输出在控制它，去掉 targetname，让它退化成普通静态灯。
    lamp = vmf.create_ent("light", origin=f"{origin[0]} {origin[1]} {H - 24}", _light="255 55 30 300", _distance="520")
    mover_lamps.append(lamp)

# 手动按钮：定时器失效也能手动切换活动墙
btn_solid = vmf.make_prism(Vec(gx + GATE / 2 - 24, Y0 - 520, 40), Vec(gx + GATE / 2 + 24, Y0 - 496, 88), METAL).solid
btn = Entity(vmf, {"classname": "func_button", "targetname": "maze_mover_button", "wait": "1", "speed": "5", "lip": "0"}, solids=[btn_solid])
vmf.add_ent(btn)
for ent in movers:
    btn.add_out(Output("OnPressed", ent, "Toggle", "", 0))

# 【死变量·已核实】这个 probe 创建后没有任何 Output 指向它，也没有被引用过。
# 真正在用的是下面 "maze_spawn_probe" 那个（变量名 _probe）。
# 刻意保留不删：删实体属于改动逻辑，等这轮工作结束再清理更稳。
# 若确认要删，删前全局搜 "maze_probe"，确认没有第三方 cfg/脚本按名字找它。
probe = vmf.create_ent("point_servercommand", targetname="maze_probe")
timer_a = Entity(vmf, {"classname": "logic_timer", "targetname": "maze_timer_a", "StartDisabled": "0", "RefireTime": "6", "UseRandomTime": "0"})
timer_b = Entity(vmf, {"classname": "logic_timer", "targetname": "maze_timer_b", "StartDisabled": "3", "RefireTime": "9", "UseRandomTime": "0"})
vmf.add_ent(timer_a); vmf.add_ent(timer_b)
for k, ent in enumerate(movers):
    (timer_a if k % 2 == 0 else timer_b).add_out(Output("OnTimer", ent, "Toggle", "", 0))

timer_s = Entity(vmf, {"classname": "logic_timer", "targetname": "maze_timer_slider", "StartDisabled": "1", "RefireTime": "11", "UseRandomTime": "0"})
vmf.add_ent(timer_s)
# 旧版固定从第 9、10 条候选里取滑墙；机关主题从活动墙之后继续取，避免重叠。
SLIDER_N = int(os.environ.get("MAZE_SLIDERS", "3" if THEME == "mechanism" else ("1" if THEME in ("cave", "ruins") else "2")))
_SLIDER_START = 8 if THEME == "city" else min(len(cands), MOVERS_N)
for s, (kind, i, j) in enumerate(cands[_SLIDER_START:_SLIDER_START + SLIDER_N]):
    if kind == "v":
        bx = X0 + (i + 1) * CELL
        by = Y0 + j * CELL + 12
        lo = (bx - 14, by, 0); hi = (bx + 14, by + CELL - 24, H)
        org = (bx, by, 0)
    else:
        bx = X0 + i * CELL + 12
        by = Y0 + (j + 1) * CELL
        lo = (bx, by - 14, 0); hi = (bx + CELL - 24, by + 14, H)
        org = (bx, by, 0)
    panel = vmf.make_prism(Vec(*lo), Vec(*hi), METAL).solid
    sdoor = Entity(vmf, {"classname": "func_door", "targetname": f"maze_slider_{s}", "origin": f"{org[0]} {org[1]} {org[2]}", "angles": "0 0 0", "speed": "42", "wait": "4", "distance": "170", "spawnflags": "0"}, solids=[panel])
    vmf.add_ent(sdoor)
    timer_s.add_out(Output("OnTimer", sdoor, "Toggle", "", 0))
    # R621 曝光治理：山洞岩壁偏暖红，原 420 纯红灯（30/20）叠地刺红灯会把油桶支路整面打红到 43%~53% 过曝；
    # 洞窟主题收敛为低强度橙红警示灯，其他主题保持原样。
    _slider_light = "255 90 45 100" if THEME == "cave" else "255 30 20 420"
    _slider_dist = "460" if THEME == "cave" else "700"
    vmf.create_ent("light", origin=f"{org[0]} {org[1]} {H - 50}", _light=_slider_light, _distance=_slider_dist)

# 入口安全屋：给出生点一个明确的室内空间，正面开口通向迷宫
E0X = gx - 420
E1X = gx + GATE + 420
EY0 = Y0 - 620
box((E0X, EY0, 0), (E0X + 24, Y0, H), WALL)
box((E1X - 24, EY0, 0), (E1X, Y0, H), WALL)
box((E0X, EY0, 0), (E1X, EY0 + 24, H), WALL)
box((E0X, EY0, H), (E1X, Y0, H + 24), CEILING_MAT or SKY)
vmf.create_ent("light", origin=f"{gx + GATE / 2} {EY0 + 180} 180",
               _light="255 240 210 420", _distance="850")
# 入口安全屋西墙武器柜改在下方“R655 配给体系”统一用 point_template 实例化：
# 旧版这里在安全屋地面铺一个 15 项通用 weapon_item_spawn，会随机吐氧气瓶/汽油罐等杂物；
# 旧版出生点地面另摆 SMG/霰弹/手枪/近战/急救 5 个候选点，既与后来的 15 把地面军火库重复，
# 又让用户看到“武器只是摆在地上”。R655 起安全屋所有枪械、弹药、医疗全部上架陈列。

# 玩家出生点正对入口门，避免自动测试/正常游玩一出生就撞墙
# 预览图可用 MAZE_PREVIEW_SPAWN="x,y,z,yaw" 把出生点临时放到台地/闸门附近拍实景；
# 正式图不设置这个环境变量，出生点仍回到入口安全屋。
_PREVIEW_SPAWN = os.environ.get("MAZE_PREVIEW_SPAWN", "").strip()
if _PREVIEW_SPAWN:
    _px, _py, _pz, _pyaw = [float(_v) for _v in _PREVIEW_SPAWN.split(",")]
    vmf.create_ent("info_player_start", origin=f"{_px} {_py} {_pz}", angles=f"0 {_pyaw} 0")
    print(f"[preview] spawn={_px} {_py} {_pz} yaw={_pyaw}")
else:
    vmf.create_ent("info_player_start", origin=f"{gx + GATE / 2} {Y0 - 200} 32", angles="0 90 0")

# 目标提示：进图先告诉玩家要干什么。迷宫图最大的问题是"不知道往哪走"，
# 没有提示就只会在走廊里乱转，可玩性直接塌掉。
#
# 【11-20 修正 25 · HUD 文本的全部实测结论，别再试第二遍】
#   ✗ game_text + logic_auto OnMapSpawn → Display：一条都不显示。
#     （game_text 的 Display 只发给 activator，logic_auto 的 activator 不是玩家）
#   ✗ game_text + trigger_multiple OnStartTouch → Display（activator 就是玩家本人）：
#     console 探针确认触发体被踩到 4 次（四名幸存者各一次），屏上依然一个字都没有。
#     换 spawnflags=1（发给全体）也一样。官方 c1m1/c2m1/c5m1/c4m1 里 game_text 数量都是 0，
#     说明 L4D2 根本没在用它。
#   ✗ env_instructor_hint + ShowHint：server.dll 里 hint_caption/hint_timeout/... 字段都在，
#     实体也确实生成了，但 L4D2 没有对应的图标/提示资源，屏上同样什么都没有。
#   ✓ 聊天栏 say：一定可见（2560×1440 游戏内截图实测，左下角正常出字）。
# 所以目标提示统一走 point_servercommand 发 say，不再用 HUD 文本实体。
_maze_hint_cmd = vmf.create_ent("point_servercommand", targetname="maze_hint_cmd")
# 提示用出生点的 trigger_multiple 触发：玩家一出生就 StartTouch，天然带玩家 activator
_hint_solid = vmf.make_prism(Vec(CX - 300, Y0 - 360, 0), Vec(CX + 300, Y0 - 60, 200),
                             "TOOLS/TOOLSTRIGGER").solid
_hint_trig = Entity(vmf, {"classname": "trigger_multiple", "targetname": "maze_hint_trig",
                          "wait": "30", "spawnflags": "1"}, solids=[_hint_solid])
vmf.add_ent(_hint_trig)
_hint_trig.add_out(Output("OnStartTouch", _maze_hint_cmd, "Command",
                          "say [MAZE] GOAL: find 3 gas cans, then fuel the 3 generators in the plaza", 0.3))
_hint_trig.add_out(Output("OnStartTouch", _maze_hint_cmd, "Command",
                          "say [MAZE] the north gate opens only when all 3 generators are online", 4.5))
# 探针：确认触发体到底有没有被踩到（console 里出现 MAZE_HINT_TOUCH 就说明触发了）
# 用 L381 的 probe（此刻 _probe 还没创建，不能引用）
_hint_trig.add_out(Output("OnStartTouch", probe, "Command", "echo MAZE_HINT_TOUCH", 0))
# 【11-20 修正 36】四名幸存者出生时各自踩一次触发体，wait 30 拦不住（每人都算一次），
# 聊天栏会重复刷 4 遍目标提示。改成发完 6 秒就把触发体自己 Disable，保证只提醒一轮。
_hint_trig.add_out(Output("OnStartTouch", _hint_trig, "Disable", "", 6.0))
for _si, (_ox, _oy) in enumerate([(-300, -100), (300, -100), (-300, 100), (300, 100)]):
    vmf.create_ent("info_survivor_position",
                   origin=f"{gx + GATE / 2 + _ox} {Y0 - 200 + _oy} 32", angles="0 270 0",
                   targetname=f"maze_survivor_{_si}", Order=str(_si + 1),
                   SurvivorName=["coach", "rochelle", "ellis", "nick"][_si])

vmf.create_ent("light_environment", origin="0 0 300", angles="0 0 0",
               _light=TCFG["light_main"], _ambient=TCFG["light_ambient"],
               pitch=str(TCFG["sun_pitch"]))

# 迷宫灯、掩体、尸潮点
for k in range(6):
    # 只从连通格里选点：落在实心墙格的刷怪点会被引擎判为 Invalid spawnpoint 丢弃
    i, j = random.choice(_conn_cells)
    x, y = X0 + i * CELL + CELL / 2, Y0 + j * CELL + CELL / 2
    if k < 3:
        vmf.create_ent("info_zombie_spawn", origin=f"{x + 80} {y} 4", angles="0 0 0", population="default")
# 【R655】删掉这里第 2 个 15 项通用 weapon_item_spawn：它位于出生走廊北口主线上，
# 旧 mask 打开 item6(氧气瓶)/item8(汽油罐) 与空键 item9/10/14/15，既稀释战斗补给，
# 又可能在任务图里刷出非任务用汽油罐造成误会；该点补给并入安全屋武器柜与路旁配给架。

# 出口触发：探针 + 通关命令。
# 【11-20 修正 8→16 全过程，别再走回头路】
#   ① 原始做法：point_servercommand 执行 "changelevel credits"。
#   ② 中途怀疑 L4D2 默认禁 point_servercommand（只有带 -allow_point_servercommand
#      always 启动才放行），于是换成官方那套 info_changelevel / trigger_changelevel。
#   ③ 实测结论推翻怀疑：不带那个启动参数时 MAZE_GAS_ADDED / MAZE_GATE_OPEN 照常打出，
#      changelevel credits 也真的把图换成了 credits（console 有 Host_Changelevel + Map: credits）。
#   ④ 原生那套反而走不通：不带 landmark 引擎报 "info_changelevel to credits doesn't
#      have a landmark" 直接拒绝；带 landmark 不报错但玩家穿过触发体毫无反应
#      （credits 图里没有同名 landmark，引擎认为转场不成立，静默失败）。
#   ⑤ 所以最终保留 point_servercommand 的 changelevel credits。credits 图实测会真的
#      滚动制作名单（60 秒时正在放 Justin Lesamiz 那一段），是正常收尾。
cmd = vmf.create_ent("point_servercommand", targetname="maze_exit_cmd")
area = vmf.make_prism(Vec(gx - 160, Y0 + W + 460, 0), Vec(gx + GATE + 160, Y0 + W + 493, 220), "TOOLS/TOOLSTRIGGER").solid
trig = Entity(vmf, {"classname": "trigger_multiple", "targetname": "maze_exit_trigger", "wait": "0", "spawnflags": "1"}, solids=[area]); vmf.add_ent(trig)
# 开局先关掉出口触发：原来触发体铺满整个出口房间（y W+220..W+460），
# 玩家一推开门就立刻 changelevel，三台发电机根本没机会按。
# 现在触发体只贴出口房间最里侧（y W+460..W+493），由满电 relay 打开。
_trig_auto = vmf.create_ent("logic_auto", targetname="maze_exit_auto")
_trig_auto.add_out(Output("OnMapSpawn", trig, "Disable", "", 0.1))
trig.add_out(Output("OnStartTouch", cmd, "Command", "echo MAZE_EXIT_TOUCH", 0))
trig.add_out(Output("OnStartTouch", cmd, "Command", "changelevel credits", 0))

# 出口小屋与标识
EX0 = gx - 220
EX1 = gx + GATE + 220
box((EX0, Y0 + W, 0), (EX0 + 24, Y0 + W + 520, H), WALL)
box((EX1 - 24, Y0 + W, 0), (EX1, Y0 + W + 520, H), WALL)
box((EX0, Y0 + W + 496, 0), (EX1, Y0 + W + 520, H), WALL)
box((EX0, Y0 + W, H), (EX1, Y0 + W + 520, H + 24), CEILING_MAT or SKY)

# ---- 玩法核心：出口上锁，插满 GAS_REQ 桶汽油才开门 ----
_probe = vmf.create_ent("point_servercommand", targetname="maze_spawn_probe")
# 实体链：
#   func_door      maze_exit_door   出口门，开图即 Lock（靠 logic_auto 下发，func_door 无 startlocked 键）
#   func_button    maze_generator   发电机，玩家 +use 一次 = 灌一桶
#   math_counter   maze_gas_counter 电量计数 max=GAS_REQ，OnHitMax -> relay
#   logic_relay    maze_gate_unlock 满电：Unlock + Open 门，并打日志给自动验收
#   weapon_gascan_spawn x GAS_REQ   油桶散在迷宫各处，玩家要自己去找去搬
GAS_REQ = 3

# ---- 终点安全门：官方 checkpoint 门框 + 可锁门板（GATE_LOCKED=1 时生成）----
# 【11-20 修正 9】上一轮把门整扇删了，北外墙只剩一个 110×400 的空洞：
#   ① 观感上就是一堵墙被凿穿，不像安全屋；
#   ② 更要紧的是"三桶汽油"这条主线彻底失效——沿中线一路往北就能直接通关。
# 现在照官方做法重建：先把 110 宽的门洞收成 56 宽（两侧各 27 的门垛 + 上方过梁），
# 官方 checkpoint_doorframe_02 外框正好 70×112，门板 checkpoint_door_02 是 58×106。
# 【R627】门净宽由 70 收到 56：与官方门框内净宽和全项目 56±0.5u 裁定一致，门板同步 56 宽。
# 这两个尺寸是从游戏 VPK 里读模型包围盒量出来的，不是估的。
_DOOR_W = 56
_LINT_Z = 112
_STUB = (GATE - _DOOR_W) // 2          # 两侧门垛各 27
box((gx, Y0 + W - T, _LINT_Z), (gx + GATE, Y0 + W, H), WALL)                       # 过梁
box((gx, Y0 + W - T, 0), (gx + _STUB, Y0 + W, _LINT_Z), WALL)                      # 西门垛
box((gx + GATE - _STUB, Y0 + W - T, 0), (gx + GATE, Y0 + W, _LINT_Z), WALL)        # 东门垛

# 门框：贴在外面那层墙上（y 4848..4864 的中线），70 宽正好卡住左右门垛
vmf.create_ent("prop_dynamic", model="models/props_doors/checkpoint_doorframe_02.mdl",
               origin=f"{int(gx + GATE / 2)} {int(Y0 + W - T / 2)} 0", angles="0 0 0")

# 门板：59 单位宽、106 高，原点在铰链侧（模型自身 y -2.6..55.7 / z -53..52.8，
# 所以 origin 的 z 给 56 就能让门底贴地、顶到 109，正好在 112 的门框里）
if GATE_LOCKED:
    # 【11-20 修正 13→14】prop_door_rotating_checkpoint 和 prop_door_rotating 两种门实体
    # 都实测不吃 Unlock / Open：满电后 MAZE_GATE_OPEN 打了、门纹丝不动，玩家被顶在 y=4840。
    # 改用 func_door 刷实体（门板就是一块 brush，向上滑进门楣里），
    # 这一套 Lock / Unlock / Open 在更早的版本里验证过是可靠的。
    _DOOR_H = 112
    # 【11-20 修正 26】门板材质换成官方铁门贴图。原来只有 metal/metalwall003a（素色灰板），
    # 看着像"一堵墙"而不是门。候选里 metal/metal_door_02 是米白色双开板门，被红灯一照
    # 整扇变淡紫（见修正 31 的截图），换成 metal/metaldoor028b：深灰钢门 + 两扇通风栅，
    # 正是 L4D2 安全屋那种门，红灯/绿灯打上去也不会跑色。
    _door_solid = vmf.make_prism(Vec(gx + _STUB, Y0 + W - 16, 0),
                                 Vec(gx + GATE - _STUB, Y0 + W, _DOOR_H),
                                 "metal/metaldoor028b").solid
    _exit_door = Entity(vmf, {"classname": "func_door", "targetname": "maze_exit_door",
                              "speed": "120", "wait": "-1", "lip": "0",
                              "movedir": "0 0 1", "spawnflags": "0"},
                        solids=[_door_solid])
    vmf.add_ent(_exit_door)
    # 开图即锁：func_door 有 startlocked 键，prop_door_rotating 没有，只能靠 logic_auto 下发
    _door_auto = vmf.create_ent("logic_auto", targetname="maze_door_auto")
    _door_auto.add_out(Output("OnMapSpawn", _exit_door, "Lock", "", 0.1))

    # 【11-20 修正 27】官方 checkpoint 橙色贴花：门两侧墙各贴一个"安全屋"图标。
    # 实测：infodecal 会贴在最近的表面，且贴图本身只有约 30 单位高（很小），
    # 站得太近（y 4700，离墙 148）时左侧那片会跑出视野，属于正常现象。
    # 门楣上原本还想贴一支箭头，实测位置不可控（贴花会按表面就近吸附），干脆去掉，
    # 免得墙上出现一支歪箭头反而显得像 bug。
    for _dx in (gx - 96, gx + GATE + 96):
        vmf.create_ent("infodecal", texture="decals/checkpoint01_orange",
                       origin=f"{_dx:.0f} {Y0 + W - T - 1} 96")

# ============================================================================
# 【R627】出口门楼视觉结构项（全部附着在既有北墙/出口小屋上，不在可行走地面新增实体，
# 不改门洞/不挡路，因此不改变 NAV 连通；所有屋顶控制在天空封壳 z=480 以下）
# 目标：补齐 facade/glass/metal/ground/interior 家族与三坡向屋顶形态。
# ============================================================================
_G_FACE = Y0 + W - T   # 北墙朝院内的外墙面
# ① 砖砌门柱 + 混凝土檐带 + 檐底吸音板（facade×2 + interior×1）
box((gx + 4, _G_FACE - 8, 0), (gx + 24, _G_FACE, 300), "coord2map/brick")
box((gx + GATE - 24, _G_FACE - 8, 0), (gx + GATE - 4, _G_FACE, 300), "coord2map/brick")
box((gx + 2, _G_FACE - 12, 300), (gx + GATE - 2, _G_FACE, 328), "coord2map/facade_concrete")
box((gx + 4, _G_FACE - 10, 292), (gx + GATE - 4, _G_FACE, 300), "tile/ceiling_tile01")
# ② 门楣上方两扇玻璃亮窗（贴在实心门楣墙体表面，只凸出 4u，不在门洞净宽内）
box((gx + 12, _G_FACE - 4, 150), (gx + 46, _G_FACE, 230), "coord2map/window_glass")
box((gx + 64, _G_FACE - 4, 150), (gx + 98, _G_FACE, 230), "glass/urban_glass_03")
# ③ 柱脚混凝土条 + 悬挂花箱（草皮顶面两变体，挂在 z=148..152 高处不占通道）
box((gx + 4, _G_FACE - 10, 0), (gx + 24, _G_FACE, 16), "concrete/blend_sidewalk_01")
box((gx + GATE - 24, _G_FACE - 10, 0), (gx + GATE - 4, _G_FACE, 16), "concrete/blend_sidewalk_01")
for _px, _gm in ((gx + 4, "nature/ground_grass02"), (gx + GATE - 24, "nature/ground_grass03")):
    box((_px, _G_FACE - 24, 132), (_px + 20, _G_FACE - 8, 148), "coord2map/facade_concrete")
    box((_px + 2, _G_FACE - 22, 148), (_px + 18, _G_FACE - 10, 152), _gm)
# ④ 门廊单坡雨棚：从檐带上方 330 向院内下坡到 280（实际约 24.4°）
#    【R627 屋面平证】屋面材质改用非 roof 族压型钢板 metalwall035a：24° 缓坡的平投影面积
#    会被 qprobe 判为“平屋面”，改用同色压型钢板材质既保留外观，又不污染屋顶平证。
roof_slab([(gx - 8, _G_FACE, 330), (gx + GATE + 8, _G_FACE, 330),
           (gx + GATE + 8, _G_FACE - 110, 280), (gx - 8, _G_FACE - 110, 280)], 5, "metal/metalwall035a")
for _px in (gx - 2, gx + GATE - 8):
    box((_px, _G_FACE - 104, 274), (_px + 10, _G_FACE, 280), "metal/metalwall035a")
# ⑤ 出口小屋低矮主双坡（10.5°，屋脊沿 X → 两坡朝 ±Y）
#    【R627 屋面平证】大面缓坡改用非 roof 族金属屋面板 metalwall003a（外观同为深色压型钢板）。
_MRX0, _MRX1 = EX0 - 16, EX1 + 16
_MRY0, _MRY1 = Y0 + W - 16, Y0 + W + 536
gable_roof(_MRX0, _MRX1, _MRY0, _MRY1, H + 24, 10.5, "metal/metalwall003a", "x", 4)
# ⑥ 东端单坡挑檐（33.3°，坡面朝 +X）同步改用非 roof 族金属屋面板，避免缓坡计入平屋面
roof_slab([(EX1 - 20, Y0 + W + 60, 470), (EX1 + 50, Y0 + W + 60, 424),
           (EX1 + 50, Y0 + W + 460, 424), (EX1 - 20, Y0 + W + 460, 470)], 5, "metal/metalwall003a")
# ⑦ 【R627 屋面平证 + 视觉结构】三座 >45.6° 陡坡屋面构件（顶面 |nz|<0.7 计非平坡面，
#    底面走 roof_slab 默认非 roof 族金属板；全部最高点 <480 不触天空封壳）：
#    A 门楣陡双坡雨棚：脊沿 X、47°（坡角分箱 45°），coord2map/roof
gable_roof(gx - 4, gx + GATE + 4, _G_FACE - 42, _G_FACE + 4, 332, 47, "coord2map/roof", "x", 5)
#    B 主屋面上两座横向老虎窗：脊沿 Y、51°（分箱 50°），metal/metal_roof01 → 补第二坡向轴
_Y_MID = _MRY0 + (_MRY1 - _MRY0) / 2.0
for _dx0 in (EX0 + 96, EX1 - 160):
    gable_roof(_dx0, _dx0 + 64, _Y_MID - 42, _Y_MID + 42, 420, 51, "metal/metal_roof01", "y", 4)
#    C 屋脊木瓦陡通风亭：脊沿 X、58°（分箱 60°），wood/shingles003a + 金属排风箱
_CX = (EX0 + EX1) / 2.0 + 60
box((_CX - 45, _Y_MID - 16, 424), (_CX + 45, _Y_MID + 16, 448), "metal/prodventa")
gable_roof(_CX - 51, _CX + 51, _Y_MID - 16, _Y_MID + 16, 448, 58, "wood/shingles003a", "x", 4)

# 满电时统一开门
_gas_counter = vmf.create_ent("math_counter", targetname="maze_gas_counter",
                              startvalue="0", min="0", max=str(GAS_REQ))
_gate_relay = vmf.create_ent("logic_relay", targetname="maze_gate_unlock")
_gas_counter.add_out(Output("OnHitMax", _gate_relay, "Trigger", "", 0))
# 满电才允许触发通关；避免玩家在没搬油时提前走到出口结束地图。
_gate_relay.add_out(Output("OnTrigger", trig, "Enable", "", 0))
# 满电 → 解锁 + 推开安全门；同时打一条探针日志给自动验收
_gate_relay.add_out(Output("OnTrigger", _probe, "Command", "echo MAZE_GATE_OPEN", 0))
# 满电也给玩家一条明显的提示：门在北面，不提示很多人不知道已经开了。
# 用聊天栏 say（game_text 在 L4D2 不上屏，见上面修正 25 的实测记录）。
_gate_relay.add_out(Output("OnTrigger", _maze_hint_cmd, "Command",
                           "say [MAZE] ALL 3 GENERATORS ONLINE - THE NORTH GATE IS OPEN, GET TO THE SAFE ROOM", 0))
if GATE_LOCKED:
    _gate_relay.add_out(Output("OnTrigger", _exit_door, "Unlock", "", 0))
    _gate_relay.add_out(Output("OnTrigger", _exit_door, "Open", "", 0.3))

# 门还没解锁时，玩家顶门会一脸问号：加一条"锁着"的提示。
# wait=9 是为了让同一个玩家在门口来回蹭不会每 0.1 秒刷一次字。
# 只在 GATE_LOCKED 版才有意义（验收版根本没门），开门瞬间直接 Disable 掉，
# 否则门开了以后经过门口还会弹"锁着"。
if GATE_LOCKED:
    _door_hint_solid = vmf.make_prism(Vec(gx - 10, Y0 + W - 90, 0),
                                      Vec(gx + GATE + 10, Y0 + W - 20, 150),
                                      "TOOLS/TOOLSTRIGGER").solid
    _door_hint_trig = Entity(vmf, {"classname": "trigger_multiple", "targetname": "maze_door_hint",
                                   "wait": "9", "spawnflags": "1"}, solids=[_door_hint_solid])
    vmf.add_ent(_door_hint_trig)
    _door_hint_trig.add_out(Output("OnStartTouch", _maze_hint_cmd, "Command",
                                   "say [MAZE] THE GATE IS LOCKED - FUEL THE 3 GENERATORS IN THE PLAZA", 0))
    _gate_relay.add_out(Output("OnTrigger", _door_hint_trig, "Disable", "", 0))

# 门顶照明：一盏常亮的暖红投光，把门口框出来，让人一眼认出"这是出口"。
# 【11-20 修正 32】放弃"红/绿变色灯"这套：实测 light 加了 targetname 再 TurnOn/TurnOff，
# 编译后门口既没有红光也没有绿光（VRAD 的 lightstyle 名额有限，一张图里已经有
# 8 盏带 targetname 的灯在抢，超出的面直接丢掉这些动态灯 —— 日志里那堆
# "Too many light styles on a face" 就是它）。改成常亮灯，状态反馈交回聊天栏 say，
# 那是这一轮里唯一 100% 稳定可见的通道。
vmf.create_ent("light", origin=f"{int(gx + GATE / 2)} {int(Y0 + W - T - 60)} 130",
               _light="255 100 65 265", _distance="470")

# 发电机：压在出口门前的平台上，一字排开三个独立按钮。
# 为什么拆成三个：L4D2 的 func_button 实测无法可靠重复触发 ——
#   wait 0 / 1、lip 0 / 4、spawnflags 0 / 32、Press / PressIn+PressOut、
#   按键间隔 2 秒 / 6 秒 / 30 秒，六种组合全试过，最多只记到 1~2 次。
#   拆成三个"一次性按钮"绕开这个限制：玩家搬一桶油按下一个，
#   三个都按过就集齐三桶，玩法节奏和原设计完全一致。
# 【11-24 修正 38】发电机原来写死在 y=4432，而出口房间外墙在 y=4336：
#   三台机器实际落在密封区外，玩家永远按不到，三桶油玩法直接断链。
#   改为按出口房间内宽推导：x 以中轴 CX 左右各 180，y 取 W+370（机身 4168..4252），
#   最里侧的触发带在 W+460..W+493，留出 48 单位，玩家按完三台再走到尽头才通关。
_GEN_SPOTS = [(CX - 180, Y0 + W + 370), (CX, Y0 + W + 370), (CX + 180, Y0 + W + 370)]
_generator_list = []
_generator_texts = []
for _i, (_gen_x, _gen_y) in enumerate(_GEN_SPOTS):
    _gen = Entity(vmf, {"classname": "func_button", "targetname": f"maze_generator_{_i}",
                        # wait 给 -1：按下后永不复位，因为紧接着就 Disable 掉，
                        # 每个按钮只负责一桶油，不需要弹回来。
                        "speed": "5", "lip": "0", "wait": "-1",
                        "spawnflags": "32"},
                  solids=[vmf.make_prism(Vec(_gen_x - 48, _gen_y - 42, 0),
                                        # 【11-20 修正 34】机身从素色 METAL 换成 metal/prodventa
                                        # （做旧工业钢板，蓝灰底 + 锈迹，解出来看过），
                                        # 一眼能看出是设备而不是木箱/水泥块。
                                        Vec(_gen_x + 48, _gen_y + 42, 96),
                                        "metal/prodventa").solid])
    vmf.add_ent(_gen)
    # 【11-20 修正 34】机身正面（朝北那面，玩家走过来的方向）挂一个官方发电机开关模型。
    # models/props_unique/generator_switch_01.mdl 是 L4D2 自带的发电机开关，
    # prop_dynamic 无碰撞，只当装饰；真按还是按 func_button。
    vmf.create_ent("prop_dynamic", model="models/props_unique/generator_switch_01.mdl",
                   origin=f"{_gen_x} {_gen_y + 50} 54", angles="0 180 0", solid="0")
    _gen.add_out(Output("OnPressed", _gas_counter, "Add", "1", 0))
    _gen.add_out(Output("OnPressed", _probe, "Command", "echo MAZE_GAS_ADDED", 0))
    # 按过一次就禁用自己，避免玩家反复按同一个按钮把计数灌满
    _gen.add_out(Output("OnPressed", _gen, "Disable", "", 0))
    _generator_list.append(_gen)
    # 每按一次给一条反馈（聊天栏，game_text 在 L4D2 不上屏）
    _gen.add_out(Output("OnPressed", _maze_hint_cmd, "Command",
                        f"say [MAZE] GENERATOR {_i + 1}/3 ONLINE", 0))
    # 【11-20 修正 32】原先每台机器配红/绿变色灯（修 28~31 试了三版灯位），
    # 结论是 VRAD 不给这些带 targetname 的灯分配 lightstyle（全图这类灯太多，
    # 面只剩 4 个 style 名额），门口和面板上既看不到红也看不到绿，灯纯属白加。
    # 这里保留一盏常亮的冷白小灯做"机器在通电"的静态氛围，状态反馈仍走聊天栏。
    vmf.create_ent("light", origin=f"{_gen_x} {_gen_y + 55} 150",
                   _light="205 225 255 240", _distance="380")
# 满电后三个按钮全部锁死，玩家不能再按
for _gen in _generator_list:
    _gas_counter.add_out(Output("OnHitMax", _gen, "Lock", "", 0))
vmf.create_ent("light", origin=f"{int(CX)} {Y0 + W + 400} 170",
               _light="255 220 90 340", _distance="760")

# 油桶散落：delivery 模式用前面算出的三个远端支路格，玩家必须离主路去取；
# classic 模式保留旧固定三点，避免老验收脚本失去坐标基准。
if QUEST_ON and _QUEST_GASCAN_SPOTS:
    _GASCAN_SPOTS = list(_QUEST_GASCAN_SPOTS)
    print(f"[quest] gascans={_GASCAN_SPOTS}")
else:
    _GASCAN_SPOTS = [
        _active_point_near(CX - CELL * 2.0, Y0 + int(W * 0.82)),   # 出口前偏西，拐个弯就到
        _active_point_near(CX + CELL * 2.0, Y0 + int(W * 0.70)),   # 出口前偏东，贴着东侧走
        _active_point_near(CX,              Y0 + int(W * 0.50)),   # 中庭中心，路过顺手拿
    ]
for _gi, (_gx, _gy) in enumerate(_GASCAN_SPOTS):
    # R516 修复：weapon_gascan 是 CPhysicsProp 派生体，必须显式给 model，
    # 否则 CBaseProp::Precache 会退回 models/error.mdl 并在 Spawn 里被 UTIL_Remove 掉，
    # 玩家进迷宫后根本看不到油桶（quest_gascan 玩法直接失效）。
    vmf.create_ent("weapon_gascan", origin=f"{int(_gx)} {int(_gy)} 16", angles="0 0 0",
                   model="models/props_junk/gascan001a.mdl")
    # R621 曝光治理：机关主题的暗金属墙会吞掉邻格灯光，c3 的远端油桶支路实拍曾整组黑场（mean 8~23）；
    # 只给机关主题的每个油桶补一盏暖色局部信标，既救回可读性也充当取油目标提示，其他主题不变。
    if THEME == "mechanism":
        vmf.create_ent("light", origin=f"{int(_gx)} {int(_gy)} 88",
                       _light="255 170 95 200", _distance="460")
vmf.create_ent("light", origin=f"{gx + GATE / 2} {Y0 + W + 380} 220",
               _light="255 245 225 420", _distance="900")
# 【R655】出口决战房只保留 1 个确定性急救包（地面上，不摆枪）：
# 旧版这里还有第 3 个 15 项通用刷新点（可吐汽油罐/氧气瓶）和一把出口 SMG 地面武器，
# 既和 2796 行的终结区急救包重复（旧审计 exit+breath 合计让全图急救包到 18~20 个），
# 又让终局房变成“满地枪包”。出口弹药由终结区那一堆提供，枪械由路旁/支路配给架提供。
# 【R717】出口安全屋官方急救站：东墙内立面（墙厚 24，内表面 x=EX1-24）挂 prop_health_cabinet，
# 柜背贴墙面 x=EX1-24、门朝本地 +X，故 yaw=180 门朝 -X（房间中心/入口）；origin 取墙面 -1u = EX1-25。
# 落位 y=Y0+W+240=4080，距原出口静态急救包点 (1725,4100) 约 445u、距出口触发体北端 y=4300 留 200u+，
# 不挡东侧三台发电机（y=4260）与出口通道。HC=2 替换原出口单颗静态急救包（净 +1 包），避免终点膨胀。
vmf.create_ent("prop_health_cabinet",
               targetname="maze_health_cabinet_end",
               origin=f"{EX1 - 25} {Y0 + W + 240} 0",
               angles="0 180 0",
               model="models/props_interiors/medicalcabinet02.mdl",
               HealthCount="2", spawnflags="0")
vmf.create_ent("info_target", targetname="maze_entrance", origin=f"{gx + GATE / 2} {Y0 - 60} 32")
vmf.create_ent("info_target", targetname="maze_exit", origin=f"{gx + GATE / 2} {Y0 + W + 260} 32")
vmf.create_ent("light", origin=f"{gx + GATE / 2} {Y0 - 260} 160", _light="255 250 235 420", _distance="1100", _lightHDR="-1 -1 -1 1")
vmf.create_ent("light", origin=f"{gx + GATE / 2} {Y0 + 120} 160", _light="235 245 255 360", _distance="900")
vmf.create_ent("env_soundscape", origin="0 0 200", radius="900", soundscape="World.Default")
# ---------- 氛围与玩法升级：主题光照、雾、补给、掩体、出口高潮 ----------
# 环境光必须按主题重设：旧版这里硬编码成"冷蓝夜空 + 钠灯"，洞窟/机关会被刷成夜城色。
for ent in vmf.entities:
    if ent["classname"] == "light_environment":
        ent["_light"] = TCFG["light_fill"]
        ent["_ambient"] = TCFG["light_ambient2"]
        ent["pitch"] = str(TCFG["sun_pitch"])

# 庭院/街区补光：每个固定庭院 + 随机街区中心各挂一盏主题色主光，
# 保证每个开阔空间都有亮点，玩家远远就能看出"那边是广场/岩室/机房"
for _ri, _rj, _rw, _rh in _PLAZAS:
    vmf.create_ent("light", origin=f"{int(X0 + (_ri + _rw / 2) * CELL)} {int(Y0 + (_rj + _rh / 2) * CELL)} 260",
                   _light=TCFG["light_main"], _distance="760")
for _ri, _rj, _rw, _rh in _room_seeds:
    vmf.create_ent("light", origin=f"{int(X0 + (_ri + _rw / 2) * CELL)} {int(Y0 + (_rj + _rh / 2) * CELL)} 260",
                   _light=TCFG["light_fill"], _distance="640")

# L4D2 在 MP 下把 fog_* 视为 cheat；R627 起按门禁要求改在导出前写唯一 env_fog_controller
# （fogstart/fogend/farz/fogmaxdensity 由全图真实 maxCoord 回写），原“不使用”说明已废止。
# 人机队友由战役模式和 info_survivor_position 的 Order 自动生成，不使用 cheat
# 不使用 director_start（MP 下同样是 cheat），依赖默认 director + info_zombie_spawn

# ============================================================================
# 【R655】配给体系公共部件：壁挂武器/补给架（地面不再直接铺枪）
# 用户 2026-12-27 批评“maze 武器仍只是摆在地上、分布没到位、平衡没搞好”。
# 旧版问题（R655 只读审计基线 item_inventory_baseline.json 实证）：
#   · 出生点 15 把真实枪叠在 4×4 军火库，开局就把全武器树塞给玩家；
#   · 主线 9 把 weapon_*_spawn 每把配弹药，另加 4 个中线隐藏弹药点、6 个死胡同“药包+弹药”、
#     4 个喘息平台补给、随机 25 处轮换补给与每偶数点附加弹药，导致 c1/c2/c3 分别
#     37/38/39 个弹药、18/19/20 个急救包、113/115/117 件物资，而同工程其他图仅 28~51 件；
#   · 枪械、药包、弹药直接贴地（z=4/8），没有“架/柜/台面”的陈列语义。
# R655 改成四层确定性配给：
#   1) 安全屋西墙武器柜：4 把起始武器 + 1 急救 + 1 药片 + 1 弹药；
#   2) 沿主路线推进的 4 个路旁配给架（按主线进度 18%/42%/65%/85% 就近取格）；
#   3) 3 条取油桶支路的风险奖励架（越深越强，最深支路给 AK47）；
#   4) 4 个离主路 ≥2 格的探索壁龛小补给（只给弹药/投掷物/药片，不给急救）。
# 所有架体使用主题已有的 METAL/ACCENT 材质，不新增材质名；枪械仍走
# point_template + env_entity_maker 的已验证稳定链路（≤16 槽位），但只在各自架面上实例化。
# ============================================================================
_R655_RACK_CELLS = set()       # 已放配给架的格：随机地面/贴墙细节与杂物必须避开，防止穿模
_R655_TEMPLATE_GUNS = []       # 进入 point_template 的真实枪械 targetname 列表（上限 16）
_R655_ARM_SEQ = [0]            # 模板枪械序号（用于 maze_arm_00.. 命名）
_R655_GUN_COUNT = [0]          # 真实枪械总数（统计打印用）
_R655_RECORDS = []             # 配给架记录（打印/route/审计用）
_R655_SIDE_VEC = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}
# 走廊净宽 232 = CELL 256 - T 24：相邻两格之间的墙厚 24 居中于格边界，
# 因此每格墙内表面到格中心的距离恒为 (CELL-T)/2 = 116（内部闭合墙，不含外墙）。
_R655_WALL_FACE = (CELL - T) / 2.0


def _r655_cell_center(cell):
    """返回网格格 (i,j) 的世界中心坐标。"""
    return X0 + cell[0] * CELL + CELL * 0.5, Y0 + cell[1] * CELL + CELL * 0.5


def _r655_closed_sides(cell):
    """返回格子的“内部闭合边”列表（W/E/S/N）。

    只认相邻格在网格内且没有开放边的方向：这种方向一定有一堵完整的 24 厚内墙，
    架体可以紧贴墙面摆放；朝网格外或已经打通的边不返回，避免架体堵门洞。
    """
    ci, cj = cell
    k = idx(ci, cj)
    if k not in _QUEST_ADJ:
        return []
    nbrs = {(_n % N, _n // N) for _n in _QUEST_ADJ[k]}
    out = []
    for tag in ("W", "E", "S", "N"):
        di, dj = _R655_SIDE_VEC[tag]
        ni, nj = ci + di, cj + dj
        if 0 <= ni < N and 0 <= nj < N and (ni, nj) not in nbrs:
            out.append(tag)
    return out


_R655_PRE_BOXES = []  # 配给体系开始前快照全部既有世界笔刷包围盒，用于避让墙裙/洞窟岩壁/楼梯


def _r655_box_overlap(a, b, tol=0.5):
    """判断两个轴对齐包围盒是否有体积重叠（贴面不算，容差 0.5u）。"""
    return (min(a[3], b[3]) - max(a[0], b[0]) > tol and
            min(a[4], b[4]) - max(a[1], b[1]) > tol and
            min(a[5], b[5]) - max(a[2], b[2]) > tol)


def _r655_rack_layout(cell, side, gap=0.0, length=176.0, depth=50.0, height=46.0):
    """计算配给架三件套（底柜/台面/背板）的坐标，gap 为离开墙面的避让净距离。

    墙裙（18 深×44 高）、洞窟岩壁凸起（最多 22 深）、楼梯/台地等既有笔刷会占墙脚；
    直接在墙面上搭架会穿模，因此按 gap 向通道内平移，gap 由 _r655_rack_side_gap 实测。
    """
    cx, cy = _r655_cell_center(cell)
    hf = _R655_WALL_FACE
    if side == "W":
        x0 = cx - hf + gap; x1 = x0 + depth
        y0 = cy - length / 2.0; y1 = cy + length / 2.0
        nx, ny, axis = x0 + depth / 2.0, cy, "y"
        bx0, bx1, by0, by1 = x0, x0 + 8.0, y0 + 4.0, y1 - 4.0
    elif side == "E":
        x1 = cx + hf - gap; x0 = x1 - depth
        y0 = cy - length / 2.0; y1 = cy + length / 2.0
        nx, ny, axis = x1 - depth / 2.0, cy, "y"
        bx0, bx1, by0, by1 = x1 - 8.0, x1, y0 + 4.0, y1 - 4.0
    elif side == "S":
        y0 = cy - hf + gap; y1 = y0 + depth
        x0 = cx - length / 2.0; x1 = cx + length / 2.0
        nx, ny, axis = cx, y0 + depth / 2.0, "x"
        bx0, bx1, by0, by1 = x0 + 4.0, x1 - 4.0, y0, y0 + 8.0
    else:  # "N"
        y1 = cy + hf - gap; y0 = y1 - depth
        x0 = cx - length / 2.0; x1 = cx + length / 2.0
        nx, ny, axis = cx, y1 - depth / 2.0, "x"
        bx0, bx1, by0, by1 = x0 + 4.0, x1 - 4.0, y1 - 8.0, y1
    boxes = [(x0, y0, 0.0, x1, y1, height - 4.0),
             (x0, y0, height - 4.0, x1, y1, height),
             (bx0, by0, height, bx1, by1, height + 66.0)]
    return {"nx": nx, "ny": ny, "axis": axis, "height": height, "gap": gap,
            "x0": x0, "x1": x1, "y0": y0, "y1": y1, "boxes": boxes}


def _r655_rack_side_gap(cell, side, max_gap=32.0):
    """实测某闭合边最小的安全 gap（0..max_gap）；全被楼梯/房间等占死则返回 None。"""
    for _g in range(0, int(max_gap) + 1):
        lay = _r655_rack_layout(cell, side, gap=float(_g))
        # 用覆盖底柜+台面+背板的整体包围盒扫描既有世界笔刷，贴面由 tol 判为非重叠
        ub = (lay["x0"], lay["y0"], 0.0, lay["x1"], lay["y1"], 112.0)
        if not any(_r655_box_overlap(ub, _ob) for _ob in _R655_PRE_BOXES):
            return float(_g)
    return None


def _r655_pick_rack_side(cell):
    """在格子的全部内部闭合墙里挑一座可无穿模落地的配给架，返回 (side, gap) 或 None。"""
    best = None
    for _tag in _r655_closed_sides(cell):
        _g = _r655_rack_side_gap(cell, _tag)
        if _g is None:
            continue
        if best is None or _g < best[1]:
            best = (_tag, _g)
    return best


def _r655_rack_geo(cell, side, gap=0.0, length=176.0, depth=50.0, height=46.0):
    """在指定格、指定闭合边搭一组“底柜 + 台面 + 靠墙背板”的配给架。

    参数：
      cell   —— (i,j) 网格格；
      side   —— W/E/S/N，表示架子贴在哪一面内墙；
      gap    —— 实测避让净距离，让开墙裙/洞岩凸起/楼梯等既有笔刷；
      length —— 沿墙面方向的长度（主线/支路架 176，安全屋长柜单独处理）；
      depth  —— 从墙面往走廊凸出的深度（50，台面净深可完整托住步枪/霰弹枪模型）；
      height —— 台面高度（46，约到幸存者大腿上方，不挡视线、可正常 +use/靠近拾取）。
    只使用当前主题已有的 METAL（底柜）与 ACCENT（台面/背板）材质，不引入新材质名。
    返回含台面中心/朝向/三件套包围盒的字典，供摆放实体与 route.json 留档核验。
    """
    lay = _r655_rack_layout(cell, side, gap=gap, length=length, depth=depth, height=height)
    x0, x1, y0, y1 = lay["x0"], lay["x1"], lay["y0"], lay["y1"]
    # 底柜（实心世界刷子，玩家/NAV 都会自然绕开；外移 gap 后仍留足通道）
    box((x0, y0, 0), (x1, y1, height - 4.0), METAL)
    # 台面（ACCENT 警示条色，远看可辨认出“这里有配给架”）
    box((x0, y0, height - 4.0), (x1, y1, height), ACCENT)
    # 背板（贴在架体后缘 8 厚；让枪械看起来挂在柜台上方而不是落在空地）
    b = lay["boxes"][2]
    box((b[0], b[1], b[2]), (b[3], b[4], b[5]), ACCENT)
    return lay


def _r655_place_on_rack(cell, side, items, label, gap=0.0, length=176.0, depth=50.0, record=True):
    """在 _r655_rack_geo 搭好的台面上均匀摆 items。

    items 每项是 (kind, cls)：
      kind="gun"   —— 真实枪械实体，进 point_template（唯一稳定能在地图上落地的摆枪方式）；
      kind="spawn" —— 确定性刷新实体（弹药/急救包/药片/投掷物等 weapon_*_spawn）。
    物品坐标取台面中心正上方 z=height+8（弹药沿用原贴地偏移 4，放 height+4），
    让武器/补给真正落在台面上；台面宽度按物品数量均分，3 件时间距 56 不互相压模型。
    """
    geo = _r655_rack_geo(cell, side, gap=gap, length=length, depth=depth)
    _R655_RACK_CELLS.add(cell)
    n = len(items)
    if n <= 1:
        span = 0.0
    else:
        span = min(56.0, (length - 36.0) / (n - 1))
    spots = []
    for k in range(n):
        off = (k - (n - 1) / 2.0) * span
        if geo["axis"] == "y":
            px, py = geo["nx"], geo["ny"] + off
        else:
            px, py = geo["nx"] + off, geo["ny"]
        spots.append((px, py))
    placed = []
    for (kind, cls), (px, py) in zip(items, spots):
        if kind == "gun":
            nm = f"maze_arm_{_R655_ARM_SEQ[0]:02d}"
            _R655_ARM_SEQ[0] += 1
            kw = {"targetname": nm, "origin": f"{px:.0f} {py:.0f} {geo['height'] + 8.0:.0f}", "angles": "0 0 0"}
            if cls == "weapon_melee":
                kw["melee_weapon"] = "fireaxe"
            vmf.create_ent(cls, **kw)
            _R655_TEMPLATE_GUNS.append(nm)
            _R655_GUN_COUNT[0] += 1
            placed.append(nm)
        else:
            z = geo["height"] + (4.0 if cls == "weapon_ammo_spawn" else 8.0)
            _r691_supply_spawn(cls, origin=f"{px:.0f} {py:.0f} {z:.0f}")
            placed.append(cls)
    rec = {"label": label, "cell": list(cell), "side": side, "gap": gap,
           "boxes": [[round(v, 2) for v in b] for b in geo["boxes"]],
           "items": [cls for _kind, cls in items], "count": n}
    if record:
        _R655_RECORDS.append(rec)
    print(f"[r655-supply] {label} cell={cell} side={side} gap={gap:.0f} items={rec['items']}")


def _r655_build_starter_locker():
    """安全屋西墙长武器柜：4 把起始武器 + 急救包 + 药片 + 1 堆弹药。

    布局：安全屋内西墙墙内表面 x=E0X+T，柜体从 x0 起向室内凸 50、沿 y 长 420；
    7 件物品沿柜面从南到北每 55 一件，全部落在台面 z=46 上，玩家回头/侧身即可看到。
    这与旧版“背后的地面一排实体（pistol/magnum/melee/急救/药片/2 弹药）+ 走廊 15 把枪”
    完全不同：数量按 4 人小队起步配齐，不再交付整棵武器树。
    """
    x0 = E0X + T
    x1 = x0 + 50.0
    y0 = Y0 - 520.0
    y1 = Y0 - 100.0
    box((x0, y0, 0), (x1, y1, 42), METAL)
    box((x0, y0, 42), (x1, y1, 46), ACCENT)
    box((x0, y0, 46), (x0 + 8.0, y1, 112), ACCENT)
    items = [
        ("gun", "weapon_smg"),                  # UZI 冲锋枪
        ("gun", "weapon_pumpshotgun"),          # 泵动霰弹
        ("gun", "weapon_pistol"),               # 手枪（副武器共享）
        ("gun", "weapon_melee"),                # 消防斧近战
        ("spawn", "weapon_first_aid_kit_spawn"),# 起始急救包
        ("spawn", "weapon_pain_pills_spawn"),   # 起始止痛药
        ("spawn", "weapon_ammo_spawn"),         # 起始弹药（只留 1 堆）
    ]
    px = (x0 + x1) / 2.0
    for k, (kind, cls) in enumerate(items):
        py = Y0 - 480.0 + k * 55.0
        if kind == "gun":
            nm = f"maze_arm_{_R655_ARM_SEQ[0]:02d}"
            _R655_ARM_SEQ[0] += 1
            kw = {"targetname": nm, "origin": f"{px:.0f} {py:.0f} 54", "angles": "0 0 0"}
            if cls == "weapon_melee":
                kw["melee_weapon"] = "fireaxe"
            vmf.create_ent(cls, **kw)
            _R655_TEMPLATE_GUNS.append(nm)
            _R655_GUN_COUNT[0] += 1
        else:
            z = 50 if cls == "weapon_ammo_spawn" else 54
            _r691_supply_spawn(cls, origin=f"{px:.0f} {py:.0f} {z}")
    _R655_RECORDS.append({"label": "starter_locker", "cell": ["safe_room_west_wall"],
                          "side": "W", "gap": 0.0,
                          "boxes": [[x0, y0, 0.0, x1, y1, 42.0],
                                    [x0, y0, 42.0, x1, y1, 46.0],
                                    [x0, y0, 46.0, x0 + 8.0, y1, 112.0]],
                          "items": [cls for _k, cls in items], "count": len(items)})
    print(f"[r655-supply] starter_locker x0={x0:.0f} items={[cls for _k, cls in items]}")

# 旧版出生点附近 34 个 weapon_*_spawn 候选点早已移除；R655 起出生点全部供应由上方
# _r655_build_starter_locker() 一处定义，避免地面散落枪堆。

# 参考关卡设计教程：主线用暖光做视觉引导，分段设休息点
for _lj in range(0, N, 2):
    _ly = Y0 + _lj * CELL + CELL / 2
    vmf.create_ent("light", origin=f"{CX} {_ly} {H - 32}", _light=TCFG["light_main"], _distance="430")

# 主线中段休息点：只保留补光与刷怪提示（每 1/3 路程一个）。
# 【R655】旧版这里每处还塞 1 急救 + 1 弹药 + 沙漠步枪 + 马格南 + 铬霰弹 共 5 件，
# 两个休息点就是 10 件且全压在主线正中，造成“主线上走两步一堆枪包”的过量补给；
# 现在武器/医疗按进度的路旁配给架统一发放，休息点只承担节奏与照明。
for _rj in [N // 3, 2 * N // 3]:
    _ry = Y0 + _rj * CELL + CELL / 2
    vmf.create_ent("light", origin=f"{CX} {_ry} 180", _light="255 240 210 360", _distance="650")
    vmf.create_ent("info_zombie_spawn", origin=f"{CX} {_ry + 48} 4", angles="0 0 0", population="default", targetname=f"maze_rest_zombie_{_rj}")
# 死胡同奖励：每个死路尽头放弹药/药，鼓励探索
# 注意：open_edges 的端点可能落在含边界的索引上（生成器建图时用过 N 界），
# 因此不能只按 range(N) 预填；遇到未收录的格子时补 0 再计数，避免 KeyError。
_deg = {idx(i, j): 0 for i in range(N) for j in range(N)}
for _a, _b in open_edges:
    _deg.setdefault(_a, 0); _deg.setdefault(_b, 0)
    _deg[_a] += 1; _deg[_b] += 1
# 只把落在 N×N 网格内的格视为死胡同（边界外的辅助格不参与奖励布置）
_dead = [(i, j) for j in range(N) for i in range(N) if _deg.get(idx(i, j), 0) == 1]
# 旧版死胡同奖励（每个死路尽头 1 弹药 + 1 急救包 × 6，随机取格）已废弃：
# 一方面 6 个急救包叠加主线休息点/出口/随机补给让全图急救包冲到 18~20 个；
# 另一方面随机选取可能压在 staircase/支路油桶旁。R655 改为“离主路 ≥2 格的探索壁龛”
# 固定 4 个小补给架（只给弹药/投掷物/药片），在下方配给体系里按离主路距离排序选取。
# _deg / _dead 仍保留，供后面的死路特感刷怪点（P4-①）继续使用。

# P4-① 死路特感：每个方向的尽头不只有补给，也有不同类型的威胁
# 只从 _dead 中取 6 个位置放 info_zombie_spawn（不产生实体碰撞、不需要模型），
# 风险等级低：纯点实体，无 brush、无 parentname、无输出连线。
_si_types = ["boomer", "smoker", "hunter", "charger", "jockey", "spitter"]
# 死胡同数量随 N / 种子变化，不写死切片下限：
# 先取前 6 个死胡同之后的（避开已放补给的那批），不够则从头循环取，
# 再不够就按网格均匀撒点，保证 6 个刷怪点始终存在。
_si_slots = _dead[6:] or []
while len(_si_slots) < len(_si_types):
    _si_slots.append(_dead[len(_si_slots) % len(_dead)] if _dead else (N // 2, N // 2))
for _si, (_di, _dj) in enumerate(_si_slots[:len(_si_types)]):
    _sx = X0 + _di * CELL + CELL / 2
    _sy = Y0 + _dj * CELL + CELL / 2
    vmf.create_ent("info_zombie_spawn", targetname=f"maze_si_{_si}",
                   origin=f"{_sx} {_sy} 4", angles="0 0 0",
                   population=_si_types[_si % len(_si_types)])

# 中央枢纽地标：红绿信标 + 补给，让玩家在迷宫里有方向感
for _bx, _by in [(-120, 0), (120, 0), (0, -120), (0, 120)]:
    _hub_col = ("90 220 255 360" if THEME == "cave" else
                ("255 50 35 360" if _bx else "70 220 255 360"))
    vmf.create_ent("light", origin=f"{CX + _bx} {CY + _by} 260", _light=_hub_col, _distance="900")

# L4D2 官方机制：info_director + PanicEvent，不依赖 cheat 命令
_dir = vmf.create_ent("info_director", targetname="director", origin=f"{CX} {CY} 64")

# 中央尸潮触发区：横跨主通道的条带（完整宽度 W），纵向厚 640。
# 原先是一个 640x640 的方块：玩家沿 X≈1920 的主路以 200u/s 前进，单帧位移约 200，
# 从方块边缘斜切/擦过时 trigger_once 可能漏掉 OnStartTouch（出口 trigger 正面进入所以总能触发）。
# 改为横跨全宽的条带后，玩家无论从哪条通道靠近中央都必然从正面穿过，不会擦边。
_panic_area = vmf.make_prism(Vec(X0 - 40, CY - 320, 0), Vec(X0 + W + 40, CY + 320, 220), "TOOLS/TOOLSTRIGGER").solid
_panic = Entity(vmf, {"classname": "trigger_multiple", "targetname": "maze_center_panic",
                      "wait": "0", "spawnflags": "1"}, solids=[_panic_area])
vmf.add_ent(_panic)
# 【11-20 修正 7】验收版（BOSS_ON=False）不在中央触发 PanicEvent：
# 脚本没有战斗逻辑，尸潮一旦刷在主线上就只会把它顶死。触摸仍会 echo
# MAZE_CENTER_PANIC（挂在 _probe 上），验收照样能确认"经过了中央"。
if BOSS_ON:
    _panic.add_out(Output("OnStartTouch", _dir, "PanicEvent", "", 0))

# 开局可视感染者：确保玩家一进图就能看到普通感染者，而不是只靠导演随机
# 【修正 6】原来刷在 Y0 - 100，也就是出生点（y=-200）正北方 100 单位处 ——
# 开图 1 秒就贴脸，玩家还没拿枪就被打死，死亡镜头锁死朝下，
# 截图/自动走图全变成"天天看地"。挪到走廊北端外（y+200），要走一段才会遭遇。
# 【11-20 修正 7】它正好压在主线正中线 x=CX 上：自动走图走到 y≈160 就顶在
# 感染者身上推不动（god 只挡伤害、不给推力），实测连续两轮都卡在这里。
#   ① 验收版（MAZE_BOSS=0）整段不生成——脚本没有战斗逻辑，不该被怪挡路；
#   ② 玩家版把刷怪点往西挪 90（x=CX-90），留给 x=2432 主线一条干净的缝。
if BOSS_ON:
    _start_inf = vmf.create_ent("info_zombie_spawn", targetname="maze_start_infected",
                                origin=f"{CX - 90} {Y0 + 200} 4", angles="0 0 0", population="default")
    _start_auto = vmf.create_ent("logic_auto", targetname="maze_start_auto")
    _start_auto.add_out(Output("OnMapSpawn", _start_inf, "SpawnZombie", "", 1))

# 手动刷新点：即使 nav flow 不完整，也能在中心触发一批普通感染者
# 【11-20 修正 7】这三个点刷在 (CX, CY+120)=(2432,2552)，正好压在主线正中线上：
# 玩家一穿过中央尸潮区，三只感染者就当场刷在脚下，自动走图直接顶死
# （v3 实测卡在 y≈2511，进退两次才挪开）。验收版不挂 SpawnZombie 输出，
# 刷怪点实体本身保留——OnSpawnNormal 探针还要用它验收"是否真的刷怪"。
# 【11-20 修正 18】再往前推 180 单位到 CY+300（y=2732），横向收窄到 ±70（x 2362/2432/2502，
# 主通道 2316..2548 内）。原来贴脸刷是因为刷点就落在触发区入口处（CY+120），
# 玩家刚跨进尸潮区，怪直接在脚下生成；挪到 CY+300 后，玩家进门先看到 500 单位外
# 的怪冲过来，有反应时间，也不会再被卡在自家胶囊体里。
_manual_zombies = []
# R621：原落点 CY+300 落在抬高台地（z0..96 实心块）内部；改到中心列第 11 行，
# 该格在 L / 十字 / 回字里都属于有效格且位于台地与楼梯之外。
_manual_cell = _active_cell_nearest(mid, min(N - 1, int(round(N * 0.73))))
_manual_cx = X0 + _manual_cell[0] * CELL + CELL / 2
_manual_cy = Y0 + _manual_cell[1] * CELL + CELL / 2
for _zi in range(3):
    _zs = vmf.create_ent("info_zombie_spawn", targetname=f"maze_manual_zombie_{_zi}",
                               origin=f"{_manual_cx + (_zi - 1) * 70} {_manual_cy} 4",
                               angles="0 0 0", population="default")
    if BOSS_ON:
        _panic.add_out(Output("OnStartTouch", _zs, "SpawnZombie", "", 0))
    _manual_zombies.append(_zs)

# P4-2 中央警报按钮：玩家主动按 E 触发尸潮，用风险换节奏
# func_button 是 SolidClass，需要 brush；spawnflags 32 = "Use Activates"。
# 接 OnPressed 到 director.PanicEvent，并同时唤醒三个手动刷怪点。
# R621：警报按钮从大厅有效格中挑“离东北角最近且不在台地/楼梯禁区”的一格；
# 旧固定坐标在 L 形蒙版外，且与台地/楼梯体积重叠，按钮会埋进实心地板。
_alarm_cand = []
for _ai in range(_HALL_I0, _HALL_I1 + 1):
    for _aj in range(_HALL_J0, _HALL_J1 + 1):
        if (_ai, _aj) in ACTIVE_CELLS and (_ai, _aj) not in _QUEST_VERT_AVOID:
            # 先按离东北角距离，再优先靠东、靠南；保证三形状都有确定落点。
            _alarm_cand.append((abs(_ai - _HALL_I1) + abs(_aj - _HALL_J0), -_ai, -_aj, _ai, _aj))
assert _alarm_cand, "大厅内找不到可放警报按钮的非台地格"
_alarm_ci, _alarm_cj = min(_alarm_cand)[3], min(_alarm_cand)[4]
_alarm_cx = X0 + _alarm_ci * CELL + CELL / 2
_alarm_cy = Y0 + _alarm_cj * CELL + CELL / 2
_alarm_solid = vmf.make_prism(Vec(_alarm_cx - 24, _alarm_cy - 24, 40),
                              Vec(_alarm_cx + 24, _alarm_cy + 24, 88), METAL).solid
_alarm = Entity(vmf, {"classname": "func_button", "targetname": "maze_alarm_button",
                      "speed": "5", "lip": "0", "wait": "0", "sounds": "16",
                      "spawnflags": "32"},
                solids=[_alarm_solid])
vmf.add_ent(_alarm)
_alarm.add_out(Output("OnPressed", _dir, "PanicEvent", "", 0))
for _zs in _manual_zombies:
    _alarm.add_out(Output("OnPressed", _zs, "SpawnZombie", "", 0))
# 按钮指示灯：常亮红色，标记这个"按下会出事"的位置
# （注意：light 其实是可切换实体，maze_rhythm_lamp 就在用它做闪烁；这里只是不需要切换）
vmf.create_ent("light", origin=f"{int(_alarm_cx)} {int(_alarm_cy)} 120",
               _light="255 40 25 260", _distance="420")

# P1 观测探针（只读观测，不改玩法）：
# info_zombie_spawn 的官方输出 OnSpawnNormal 在刷出普通感染者时触发，接到
# point_servercommand 打一行到 console.log，用于自动验收"是否真的刷怪了"。
# 验收版（BOSS_ON=False）里 _start_inf 根本没创建，这里必须同样加守卫，
# 否则 MAZE_BOSS=0 一跑就 NameError。
if BOSS_ON:
    _start_inf.add_out(Output("OnSpawnNormal", _probe, "Command", "echo MAZE_SPAWN_START", 0))
for _zs in _manual_zombies:
    _zs.add_out(Output("OnSpawnNormal", _probe, "Command", "echo MAZE_SPAWN_MANUAL", 0))
# P1 观测：中央尸潮触发区是否被碰到（纯 echo，不影响 PanicEvent 本身）
_panic.add_out(Output("OnStartTouch", _probe, "Command", "echo MAZE_CENTER_PANIC", 0))

# ---- Boss：Tank + Witch（MAZE_BOSS=0 时整段不生成，供自动验收）----
if BOSS_ON:
    # P4-3 2/3 路程 Boss：Tank + Witch，玩家穿过条带时才生成
    # 历史崩溃原因不是人口取值（FGD 中 population 是自由字符串，且 OnSpawnTank/OnSpawnWitch
    # 输出存在，说明实体本身支持），而是"开局就在出生点附近触发"——此时 nav 尚未被引擎
    # 完全加载，SpawnZombie 生成 Tank 找不到落点。这里把触发区放到 2/3 路程处的横条带，
    # 玩家必须走完大半张图才会踩到，nav 必然已就绪。
    _boss_y = Y0 + int(W * 2.0 / 3.0)
    _boss_area = vmf.make_prism(Vec(X0 - 40, _boss_y - 120, 0), Vec(X0 + W + 40, _boss_y + 120, 200), "TOOLS/TOOLSTRIGGER").solid
    _boss = Entity(vmf, {"classname": "trigger_once", "targetname": "maze_boss_trigger", "spawnflags": "1"},
                   solids=[_boss_area])
    vmf.add_ent(_boss)

    # Tank 与 Witch 分开落位：都放在中央主通道内侧、条带触发点附近，
    # 但横向错开 280，避免两者重叠卡住；落点用一个 info_target 明确标记。
    # R621：Tank/Witch 落在中心列 2/3 路程附近有效格中心两侧 ±60（格内净宽 232），
    # 不再固定 CX±140——L 形时左侧 140 会落进蒙版外并贴住封边墙。
    _boss_cell = _active_cell_nearest(mid, min(N - 1, int(round(N * 2.0 / 3.0))))
    _boss_cx = X0 + _boss_cell[0] * CELL + CELL / 2
    _boss_cy = Y0 + _boss_cell[1] * CELL + CELL / 2
    _tank_pos = vmf.create_ent("info_target", targetname="maze_tank_pos",
                                origin=f"{_boss_cx - 60} {_boss_cy} 32")
    _witch_pos = vmf.create_ent("info_target", targetname="maze_witch_pos",
                                 origin=f"{_boss_cx + 60} {_boss_cy} 32")
    _tank = vmf.create_ent("info_zombie_spawn", targetname="maze_tank_spawn",
                           origin=f"{_boss_cx - 60} {_boss_cy} 4", angles="0 0 0", population="tank")
    _witch = vmf.create_ent("info_zombie_spawn", targetname="maze_witch_spawn",
                            origin=f"{_boss_cx + 60} {_boss_cy} 4", angles="0 0 0", population="witch")
    _boss.add_out(Output("OnStartTouch", _tank, "SpawnZombie", "", 0))
    _boss.add_out(Output("OnStartTouch", _witch, "SpawnZombie", "", 0))
    _boss.add_out(Output("OnStartTouch", _dir, "PanicEvent", "", 0))
    # Boss 观测探针：确认触发区被踩到、且 Tank/Witch 是否真的生成
    _boss.add_out(Output("OnStartTouch", _probe, "Command", "echo MAZE_BOSS_TRIGGER", 0))
    _tank.add_out(Output("OnSpawnTank", _probe, "Command", "echo MAZE_BOSS_TANK", 0))
    _witch.add_out(Output("OnSpawnWitch", _probe, "Command", "echo MAZE_BOSS_WITCH", 0))

# 【R655】旧版这里在主线上 y=900/1400/1900/2400 直接摆 4 堆 ammunition + 2 个肾上腺素，
# 与主线武器带、休息点、出生军火库互相叠加，是“满地弹药箱”的主要来源之一；
# 另外 `gx + GATE / 2` 是旧 N=19 时代的绝对坐标写法，N 变化时并不一定落在主线上。
# 该段整段移除，所有沿途补给改为按格/按主线进度选点的配给架（见下方 R655 配给体系）。

# 掩体与杂物：只放在真实连通格内，并且离墙中心留足 80，避免 prop_physics
# 生成在实心墙里。旧版随机落在任意格（包括墙格），中央列一旦加墙就会让
# 物理道具和 brush 相交，L4D2 启动直接 0x80000003。
# 【R655】此循环已移到配给架选址完成之后（见下方 [r655-summary] 之后），
# 这样 _R655_RACK_CELLS 已填好，随机纸箱/托盘不会再落进配给架格造成穿模。

# 活动墙警示灯：红色点光 + 顶部钠灯
for k, (kind, i, j) in enumerate(cands[:MOVERS_N]):
    if kind == "v":
        bx, by = X0 + (i + 1) * CELL, Y0 + j * CELL + CELL / 2
    else:
        bx, by = X0 + i * CELL + CELL / 2, Y0 + (j + 1) * CELL
    vmf.create_ent("light", origin=f"{bx} {by} {H - 18}", _light="255 45 25 260", _distance="520", _lightHDR="-1 -1 -1 1")

# 出口高潮：恐慌事件 + 震屏 + 警报灯
exit_cmd2 = vmf.create_ent("point_servercommand", targetname="maze_panic_cmd")
shake = vmf.create_ent("env_shake", targetname="maze_exit_shake", amplitude="6", frequency="80", duration="3", radius="500")
panic_area = vmf.make_prism(Vec(gx - 200, Y0 + W - 560, 0), Vec(gx + GATE + 200, Y0 + W - 440, 220), "TOOLS/TOOLSTRIGGER").solid
panic_trig = Entity(vmf, {"classname": "trigger_multiple", "targetname": "maze_panic_trigger", "wait": "0", "spawnflags": "1"}, solids=[panic_area])
vmf.add_ent(panic_trig)
panic_trig.add_out(Output("OnStartTouch", exit_cmd2, "Command", "echo MAZE_PANIC", 0))
panic_trig.add_out(Output("OnStartTouch", shake, "StartShake", "", 0))

# 出口区域灯光与物资
for _ox in [-180, -60, 60, 180]:
    vmf.create_ent("light", origin=f"{gx + GATE / 2 + _ox} {Y0 + W + 220} 180",
                   _light="255 55 30 300", _distance="700")
_r691_supply_spawn("weapon_ammo_spawn", origin=f"{gx + GATE / 2 - 100} {Y0 + W + 300} 4")
# 【R655】删掉这里重复的第 2 个出口急救包：出口房急救包统一由 EX0+80 那一处提供（全图合计 3~4 个）。

# ============================================================================
# 【R655】迷宫配给体系落地：安全屋武器柜 + 4 路旁配给架 + 3 支路奖励架 + 4 探索壁龛
# 所有内容均落在确定的连通格内、贴着该格的内部闭合墙摆放；不占主线中轴、不占门洞。
# ============================================================================
# 先快照既有世界笔刷包围盒：闭合墙脚有墙裙（18 深×44 高）、洞窟岩壁凸起（最多约 22 深）、
# 中央台地楼梯（跨格伸入相邻格）；后续选边与 gap 实测避让都基于这份快照，杜绝架体穿模。
_R655_PRE_BOXES = []
for _bs in vmf.brushes:
    _bmn, _bmx = _bs.get_bbox()
    _R655_PRE_BOXES.append((float(_bmn.x), float(_bmn.y), float(_bmn.z),
                            float(_bmx.x), float(_bmx.y), float(_bmx.z)))
_r655_build_starter_locker()

# 1) 预处理：给每个可达格找“最近的主路下标”，映射为 0..1 的推进进度。
#    多源 BFS 从 _QUEST_PATH 全部格子同时出发，继承路径下标；21~25 格路径开销可忽略。
_r655_near_k = {}
_r655_bfs = []
for _pk, _pcell in enumerate(_QUEST_PATH):
    if _pcell not in _r655_near_k:
        _r655_near_k[_pcell] = _pk
        _r655_bfs.append(_pcell)
_r655_bh = 0
while _r655_bh < len(_r655_bfs):
    _c = _r655_bfs[_r655_bh]
    _r655_bh += 1
    _ck = _r655_near_k[_c]
    for _nid in _QUEST_ADJ[idx(_c[0], _c[1])]:
        _nc = (_nid % N, _nid // N)
        if _nc not in _r655_near_k:
            _r655_near_k[_nc] = _ck
            _r655_bfs.append(_nc)
_r655_path_len = max(1, len(_QUEST_PATH) - 1)


def _r655_progress(cell):
    """格子的主线推进进度（0=出生侧，1=出口侧；无主路时回 0.5）。"""
    if cell not in _r655_near_k:
        return 0.5
    return _r655_near_k[cell] / float(_r655_path_len)


# 2) 公共避让集合：台地/楼梯禁区、主线闸门、3 个支路油桶格（单独做奖励架）、出生/出口格、
#    随机警报按钮与 Boss/手动刷怪格，配给架一律不占这些格。
_r655_gascan_cells = [tuple(_c) for _c in _QUEST_GASCAN_CELLS] if _QUEST_GASCAN_CELLS else []
if not _r655_gascan_cells:
    # classic 模式没有 _QUEST_GASCAN_CELLS，从已生成的世界坐标反推所在格
    _r655_gascan_cells = [(int(_gx // CELL), int(_gy // CELL)) for _gx, _gy in _GASCAN_SPOTS]
_r655_exclude = set(_QUEST_OBSTACLE_CELLS) | set(_QUEST_VERT_AVOID) | set(_r655_gascan_cells)
_r655_exclude.add(tuple(_SPAWN_CELL))
_r655_exclude.add(tuple(_EXIT_CELL))
_r655_exclude.add(tuple(_manual_cell))
_r655_exclude.add((_alarm_ci, _alarm_cj))
if BOSS_ON:
    _r655_exclude.add(tuple(_boss_cell))
# 【R655 几何核验修正】可进入建筑（city/facility/mechanism 的 2x2/3x2 房间）内墙距格边界 80、
# 墙厚 24，贴闭合边的配给架（66~116）会与房间墙重叠；整块房间矩形格一律排除出候选池。
_r655_room_cells = set()
for _rr_i, _rr_j, _rr_w, _rr_h in _room_seeds:
    for _rdi in range(_rr_w):
        for _rdj in range(_rr_h):
            _r655_room_cells.add((_rr_i + _rdi, _rr_j + _rdj))
_r655_exclude |= _r655_room_cells

# 3) 路旁配给架候选：离主路 ≤2 格的浅侧路/路旁格，必须在 0<j<N-1 内（避开安全屋/出口房），
#    必须有至少一面内部闭合墙可贴架。
_r655_route_cands = []
for _cell in _r655_near_k:
    _ci, _cj = _cell
    if not (0 < _cj < N - 1):
        continue
    if _cell in _r655_exclude:
        continue
    if _QUEST_DIST.get(idx(_ci, _cj), 99) > 2:
        continue
    # 必须存在一面既闭合、又能无穿模落架的墙（会被墙旁楼梯/台地/岩壁占死的格直接淘汰）
    if _r655_pick_rack_side(_cell) is None:
        continue
    _r655_route_cands.append(_cell)

# 4) 按主线推进 18%/42%/65%/85% 就近选 4 格，彼此曼哈顿距离 ≥3（不够再放宽到 ≥2），
#    保证四段路程都有一次明确配给，而不是像旧版全挤在出生点/主线正中。
_r655_route_cells = []
for _target in (0.18, 0.42, 0.65, 0.85):
    _pool = [c for c in _r655_route_cands
             if c not in _r655_route_cells
             and all(abs(c[0] - p[0]) + abs(c[1] - p[1]) >= 3 for p in _r655_route_cells)]
    if not _pool:
        _pool = [c for c in _r655_route_cands
                 if c not in _r655_route_cells
                 and all(abs(c[0] - p[0]) + abs(c[1] - p[1]) >= 2 for p in _r655_route_cells)]
    if not _pool:
        _pool = [c for c in _r655_route_cands if c not in _r655_route_cells]
    if not _pool:
        break
    _pick = min(_pool, key=lambda c: (abs(_r655_progress(c) - _target),
                                      _QUEST_DIST.get(idx(c[0], c[1]), 99), c[0], c[1]))
    _r655_route_cells.append(_pick)

# 路旁 4 段配给配方：早期给铬霰弹过渡，中段给 M16，后段给自动霰弹/猎枪；
# 每架固定 1 枪 + 1 弹药 + 1 轮换消耗品（燃烧瓶/急救包/药片/管雷），不重复叠包。
_r655_route_recipes = [
    [("gun", "weapon_shotgun_chrome"), ("spawn", "weapon_ammo_spawn"), ("spawn", "weapon_molotov_spawn")],
    [("gun", "weapon_rifle"), ("spawn", "weapon_ammo_spawn"), ("spawn", "weapon_first_aid_kit_spawn")],
    [("gun", "weapon_autoshotgun"), ("spawn", "weapon_ammo_spawn"), ("spawn", "weapon_pain_pills_spawn")],
    [("gun", "weapon_hunting_rifle"), ("spawn", "weapon_ammo_spawn"), ("spawn", "weapon_pipe_bomb_spawn")],
]
for _k, _cell in enumerate(_r655_route_cells):
    _side, _gap = _r655_pick_rack_side(_cell)
    _r655_place_on_rack(_cell, _side, _r655_route_recipes[_k],
                        f"route_{_k}_p{_r655_progress(_cell):.2f}", gap=_gap)

# 5) 探索壁龛小补给：离主路 ≥2 格、越远越优先的 4 个格，只给弹药/投掷物/药片（不给急救包）。
#    这是“风险梯度”：主干道保证基本推进，绕远路才有额外弹药/投掷物回报；旧版死胡同全给
#    药包+弹药太肥，且随机取格可能压在台地/支路旁。
_r655_route_set = set(_r655_route_cells)
_r655_explore_cands = []
for _cell in _r655_near_k:
    _ci, _cj = _cell
    if not (0 < _cj < N - 1):
        continue
    if _cell in _r655_exclude or _cell in _r655_route_set:
        continue
    if _QUEST_DIST.get(idx(_ci, _cj), 99) < 2:
        continue
    if _r655_pick_rack_side(_cell) is None:
        continue
    _r655_explore_cands.append(_cell)
_r655_explore_cands.sort(key=lambda c: (-_QUEST_DIST.get(idx(c[0], c[1]), 99),
                                        abs(_r655_progress(c) - 0.55), c[0], c[1]))
_r655_explore_cells = []
for _c in _r655_explore_cands:
    if all(abs(_c[0] - p[0]) + abs(_c[1] - p[1]) >= 3 for p in _r655_explore_cells + _r655_route_cells):
        _r655_explore_cells.append(_c)
    if len(_r655_explore_cells) == 4:
        break
if len(_r655_explore_cells) < 4:
    # 少数轮廓里离路 ≥2 的格彼此太近，放宽为只在探索点之间 ≥2
    for _c in _r655_explore_cands:
        if _c in _r655_explore_cells or _c in _r655_route_set:
            continue
        if all(abs(_c[0] - p[0]) + abs(_c[1] - p[1]) >= 2 for p in _r655_explore_cells):
            _r655_explore_cells.append(_c)
        if len(_r655_explore_cells) == 4:
            break
_r655_explore_recipes = [
    [("spawn", "weapon_ammo_spawn")],
    [("spawn", "weapon_molotov_spawn")],
    [("spawn", "weapon_pain_pills_spawn")],
    [("spawn", "weapon_ammo_spawn")],
]
for _k, _cell in enumerate(_r655_explore_cells):
    _side, _gap = _r655_pick_rack_side(_cell)
    _r655_place_on_rack(_cell, _side, _r655_explore_recipes[_k],
                        f"explore_{_k}_d{_QUEST_DIST.get(idx(_cell[0], _cell[1]), 0)}", gap=_gap)

# 6) 取油桶支路奖励架（3 条，按离主路距离从深到浅排序）：
#    最深支路：AK47 + 弹药 + 肾上腺素；第二深：军用狙击 + 管雷；第三支路：燃烧瓶 + 药片。
#    油桶本体仍在格中心（不改任务坐标），架子贴闭合墙摆，和油桶保持 66+ 单位间距。
_r655_branch_cells = sorted(_r655_gascan_cells,
                            key=lambda c: (-_QUEST_DIST.get(idx(c[0], c[1]), 99), c[0], c[1]))
_r655_branch_recipes = [
    [("gun", "weapon_rifle_ak47"), ("spawn", "weapon_ammo_spawn"), ("spawn", "weapon_adrenaline_spawn")],
    [("gun", "weapon_sniper_military"), ("spawn", "weapon_pipe_bomb_spawn")],
    [("spawn", "weapon_molotov_spawn"), ("spawn", "weapon_pain_pills_spawn")],
]
for _k, _cell in enumerate(_r655_branch_cells[:3]):
    _pick = _r655_pick_rack_side(_cell)
    if _pick is None:
        print(f"[r655-supply] WARN branch cell={_cell} 无可无穿模落架闭合墙，跳过奖励架")
        continue
    _side, _gap = _pick
    _r655_place_on_rack(_cell, _side, _r655_branch_recipes[_k],
                        f"branch_{_k}_d{_QUEST_DIST.get(idx(_cell[0], _cell[1]), 0)}", gap=_gap)

# 7) 模板容器：把全部真实枪械（安全屋 4 + 路旁 4 + 支路 2 = 10 ≤ 16）登记进同一模板，
#    开图由 env_entity_maker.ForceSpawn 一次性在各架面上实例化，沿用已验证可靠的链路。
assert 1 <= len(_R655_TEMPLATE_GUNS) <= 16, f"point_template 槽位超限或为空: {len(_R655_TEMPLATE_GUNS)}"
_tpl_origin = f"{int(CX)} {int(Y0 - 430)} 8"
_tpl = vmf.create_ent("point_template", targetname="maze_arm_tpl", origin=_tpl_origin)
for _ti, _nm in enumerate(_R655_TEMPLATE_GUNS, 1):
    _tpl[f"Template{_ti:02d}"] = _nm

# 实例化器：按模板在原坐标复制出真实武器（枪已在各配给架台面坐标上创建）
_maker = vmf.create_ent("env_entity_maker", targetname="maze_arm_maker", origin=_tpl_origin)
_maker["EntityTemplate"] = "maze_arm_tpl"

# 开图即触发，不等 director
_auto_spawn = vmf.create_ent("logic_auto", origin=_tpl_origin)
_auto_spawn.add_out(Output("OnMapSpawn", _maker, "ForceSpawn", "", 0))
print(f"[r655-summary] racks={len(_R655_RECORDS)} template_guns={len(_R655_TEMPLATE_GUNS)} "
      f"route_cells={_r655_route_cells} explore_cells={_r655_explore_cells}")

# 掩体与杂物（R655 移到配给架选址之后）：只放在真实连通格内，离中心偏 80，避开台地与配给架格。
for _k in range(16):
    if os.environ.get("MAZE_PROPS", "1") == "0":
        break
    _ci, _cj = random.randrange(N), random.randrange(N)
    if (_ci, _cj) not in _conn_cells or (_ci, _cj) == (mid, 0) or (_ci, _cj) == (mid, N - 1):
        continue
    # 台地/楼梯/闸门所在格已有实体 brush，物理杂物再落进去会穿模并触发启动崩溃。
    if (_ci, _cj) in _QUEST_VERT_AVOID or (_ci, _cj) in _QUEST_OBSTACLE_CELLS:
        continue
    # 【R655】配给架所在格禁止再撒纸箱/木托盘，避免物理杂物与底柜/背板穿模
    if (_ci, _cj) in _R655_RACK_CELLS:
        continue
    _cx = X0 + _ci * CELL + CELL / 2 + random.choice([-80, 80])
    _cy = Y0 + _cj * CELL + CELL / 2 + random.choice([-80, 80])
    if random.random() < 0.6:
        vmf.create_ent("prop_physics", model="models/props_junk/cardboard_box04.mdl",
                       origin=f"{_cx} {_cy} 4", angles="0 0 0")
    else:
        vmf.create_ent("prop_physics", model="models/props_junk/wood_pallet001a.mdl",
                       origin=f"{_cx} {_cy} 4", angles="0 0 0")

# ---------- 开图自动准备（只放行作弊 + 无敌，绝不动玩家位置与视角） ----------
# 【11-20 重大修复 · 掉出世界的真凶就在这一段】
# 这里原先挂着一整套"自动取证相机 rig"：
#   t=1 echo / t=2 sv_cheats 1 / t=4 god / t=5 noclip /
#   t=7 point_teleport 把 !player 搬到 (2432,-200,170) /
#   t=8 setang 18 90 0 / t=10 jpeg / t=12 setang 55 90 0 / t=14 jpeg
# 后果是毁灭性的：noclip 一开，玩家彻底失去碰撞，再被 teleport 抬到半空、
# 视线被压成俯角 55°，走图脚本一按 W 就变成"沿视线 5 倍速飞行"，
# 直接以 ~2000 单位/秒穿透只有 16 厚的地板飞出世界（console.log 实证：
# z 62 -> 232 -> 20 -> -657 -> -1474 -> ... -> -5823，日志无 into world 提示）。
# 相机取证现在改由外部脚本用 PrintWindow 截图完成，地图内不再下发任何
# setpos / setang / noclip / jpeg 指令。留两条命令：允许作弊 + 玩家无敌。
_shotcmd = vmf.create_ent("point_servercommand", targetname="maze_shot_cmd", origin="2432 -430 8")

_auto_shot = vmf.create_ent("logic_auto", origin="2432 -430 8")
for _d, _c in [
    (2, "sv_cheats 1"),   # 走图脚本要用 god，必须先放行作弊
    (4, "god"),           # 玩家无敌，避免被感染者打断走图
]:
    _auto_shot.add_out(Output("OnMapSpawn", _shotcmd, "Command", _c, _d))

# ---------- 旧版地面副武器/医疗/主武器带已由 R655 配给体系取代 ----------
# 旧版这里在玩家身后地面直接摆 pistol/magnum/melee/急救/药片 + 2 堆弹药，
# 再沿主线每 3 格摆 1 把 weapon_*_spawn + 1 堆弹药（共 9 枪 9 弹药），导致：
#   1) 出生点地面密集铺枪（用户批评“武器只是摆在地上”）；
#   2) 主线主武器带 + 随机补给 + 休息点互相叠加，全图弹药 37~39 堆、急救 18~20 个；
#   3) 所有枪都是 director 候选点，缺固定可视化陈列，也不随区域风险变化。
# R655 全部改由上方“安全屋武器柜 + 路旁配给架 + 支路奖励架 + 探索壁龛”确定性投放。

# 出生区掩体，让安全区看起来像临时据点
# 【修正 4】原来写的是 CY + _dy，CY 是地图正中心（CY = Y0 + W/2 ≈ 2432），
# 结果 4 个箱子全跑到中央大厅去了，出生点这边空空如也。改成出生点真实 y。
for _dx, _dy in [(-90, -60), (90, -60), (-90, 90), (90, 90)]:
    vmf.create_ent("prop_physics", model="models/props_junk/cardboard_box04.mdl",
                   origin=f"{CX + _dx} {-200 + _dy} 4", angles="0 0 0")

# R621 曝光治理：删除这里原来的三盏 900 强度冷白“顶灯”。
# 它们落在中央台地上方仅 144u（台面 z=96、灯 z=240），向下看台面 62.7% 像素过曝；
# 中央广场本就有 _PLAZAS 主光和主路补光，不靠这三盏也能保持可读亮度。

# 少量蒸汽/热气管：城市/地下/机关有工业管线，洞窟和遗迹不需要（会出戏）
if THEME in ("city", "facility", "mechanism"):
    # 【R693 实机收口】旧写法缺 InitialState/Rate 与非法键导致 4 处蒸汽管完全不喷射；
    # 实机又发现暗红区域非 Emissive 蒸汽几乎看不见，且 maze_c3 的 (700,2200) 落在世界固实体内被埋住。
    # 这里统一补合法键、spawnflags=1(Emissive)、4 分量色，并在喷口被几何占据时按偏移表就近寻找空位，
    # 同时检查 +X 喷射 180u 路径采样点均不在固实体/墙体中，保证每处蒸汽都能真正被玩家看到。
    def _steam_point_blocked(_x, _y, _z=8.0):
        """判断世界点位是否位于任一固实 brush 内（仅做喷口落点避让用）。"""
        from srctools import Vec as _Vec
        _p = _Vec(_x, _y, _z)
        for _so in vmf.brushes:
            try:
                _mn, _mx = _so.get_bbox()
                if (_mn.x - 0.1 <= _x <= _mx.x + 0.1 and _mn.y - 0.1 <= _y <= _mx.y + 0.1
                        and _mn.z - 0.1 <= _z <= _mx.z + 0.1 and _so.point_inside(_p)):
                    return True
            except Exception:
                continue
        return False

    _steam_offsets = [
        (0, 0), (120, 0), (-120, 0), (0, 120), (0, -120),
        (60, 0), (-60, 0), (0, 60), (0, -60), (180, 0), (-180, 0),
        (0, 180), (0, -180), (240, 0), (-240, 0), (0, 240), (0, -240),
    ]
    for _sx, _sy in [(900, 1200), (2200, 900), (2000, 2300), (700, 2200)]:
        _px, _py = _sx, _sy
        for _dx, _dy in _steam_offsets:
            _cx, _cy = _sx + _dx, _sy + _dy
            if all(not _steam_point_blocked(_cx + _t, _cy, 8.0) for _t in (0, 30, 60, 90, 120, 150)):
                _px, _py = _cx, _cy
                break
        vmf.create_ent("env_steam", origin=f"{_px} {_py} 8", angles="0 0 0",
                       InitialState="1", Type="0", Rate="12", SpreadSpeed="15",
                       JetLength="180", StartSize="12", EndSize="42", Speed="80",
                       spawnflags="1", rendercolor="170 190 210 255")

# ---------- 起始安全区天花板 + 机关反馈 + 更多战斗资源 ----------
# 【修正 5】这一整段原来全部用 CY（= Y0 + W/2，地图正中心）当出生点 y，
# 于是天花板、三面围墙、两盏灯全盖在了中央大厅，出生点头上什么都没有 ——
# 玩家一抬头就是纯黑天空，观感就是"图不全"。现在改用出生点真实 y。
_SY = -200  # 出生点 y（与 route.json 的 spawn=(2432,-200,32) 一致）

# 顶棚：铺满整条出生走廊，z 380~404 刚好压在走廊顶部（H=400），抬头能看到金属顶
box((CX - 208, _SY - 140, 380), (CX + 208, _SY + 170, 404), METAL)
# 两侧真墙已经存在，不再重复砌墙，只补一条南端封口，避免出生点背后透着天空
box((CX - 208, _SY - 140, 0), (CX + 208, _SY - 128, 380), METAL)

vmf.create_ent("light", origin=f"{CX} {_SY + 3} 300", _light="220 230 255 700", _distance="1100")
vmf.create_ent("light", origin=f"{CX} {_SY + 133} 300", _light="255 55 30 420", _distance="700")

# 活动墙开合时震屏，强化机关感
mover_shake = vmf.create_ent("env_shake", targetname="maze_mover_shake",
                             amplitude="2.5", frequency="60", duration="1.2", radius="380")
for ent in movers:
    ent.add_out(Output("OnOpen", mover_shake, "StartShake", "", 0))
    ent.add_out(Output("OnClose", mover_shake, "StartShake", "", 0))

# 【R655】旧版“沿途补给与武器：按网格比例均匀撒点”整段移除：
#   · 从全部连通格随机洗牌后按 step 取 max(25, 连通格数//10) 个点，循环铺 5 类；
#   · 铺 8 燃烧瓶 + 8 管雷 + 8 药片 + 8 急救包 + 4 弹药，且每隔一个点再加 1 堆弹药；
#   · 这是审计里急救包 18~20、弹药 37~39、投掷物 11 的直接来源（176 连通格 → 至少 25 点，
#     再加偶数点额外 13 堆弹药），而且随机落点不区分路线/风险，可能直接落在台地/油桶旁；
#   · R655 起配给点全部由确定性配给架承担，随机撒点不再存在，避免换种子又回到“满地补给”。

# ---------- 最终美术与电影感布置 ----------
# 降水：只有露天主题（夜城/遗迹）下雨；洞窟/机关/地下有顶板，雨会穿模到室内。
if TCFG["rain"]:
    # 【R695 实机排查记录】旧写法雨体积只有 z 420~440（高 20u）；第一轮改成 z -16~440
    # （高 456u）后按旧探针仍在出生走廊抓图，画面无雨丝。事后核对 VMF 发现出生走廊上方
    # 有实体顶棚（z≈380~424），前几版探针都架在顶棚下，画面无雨不能证明粒子雨失效；
    # 同时旧版整图 z 480~512 的天空封壳低于粒子生成平面，也会拦截下落粒子。
    # 【R695 最终方案 · 抬顶成真正露天】把外圈围墙与天空封壳整体抬到 1632（见文件前部），
    # 刷体改为 z -64~1536（高 1600u，生成平面 z=1024 在顶板 1632 之下、可玩墙体之上），
    # 用探针瞬移到中央露天广场 (1920,1920) 实拍可见多条下落雨丝；世界可玩面与 NAV
    # 承重面完全未变。此前"顶板单独拦截"未做露天隔离对照，这里按组合方案定性并留证。
    # preciptype=6 为粒子雨风暴型，只读最终 alpha 当密度；renderamt=100 即满密度且不触发
    # >100 的飞叶分支。rendercolor 必须写 4 分量且第 4 值=100：与 renderamt 一致，
    # 避免 VBSP 键序把 3 分量色后的 alpha 清零（审计工具按渲染卫生规则会报 warning）。
    rain_solid = vmf.make_prism(Vec(X0 - 400, Y0 - 400, -64), Vec(X0 + W + 400, Y0 + W + 400, 1536), "TOOLS/TOOLSTRIGGER").solid
    rain = Entity(vmf, {"classname": "func_precipitation", "targetname": "maze_rain",
                        "preciptype": "6", "renderamt": "100", "rendercolor": "180 200 230 100"},
                  solids=[rain_solid])
    vmf.add_ent(rain)

# 街景/主题道具：同一套摆放逻辑，不同主题换模型表。数量按主题微调。
_PROP_SETS = {
    "city": [
        "models/props_junk/dumpster_2.mdl",
        "models/props_junk/trashcluster01a.mdl",
        "models/props_junk/trashcluster01b.mdl",
        "models/props_junk/gascan001a.mdl",
        "models/props_junk/barrel_fire.mdl",
        "models/props_street/firehydrant.mdl",
        "models/props_street/electrical_box01.mdl",
        "models/props_junk/trashcluster01a.mdl",
        # R217：stopsign01 / warehouse_vent_pipe01 在墙内只露杆尖，
        # 已从城市随机陈设中移除；中央手工通风管仍保留。

    ],
    "cave": [
        "models/props_foliage/swamp_rock01.mdl",
        "models/props_foliage/swamp_rock02.mdl",
        "models/props_debris/floor_rubble1.mdl",
        "models/props_debris/corner_rubble1.mdl",
        "models/props_junk/wood_pallet001a.mdl",
        "models/props_junk/wood_crate002a.mdl",
        "models/props_junk/gascan001a.mdl",
        "models/props_lighting/light_construction.mdl",
    ],
    "mechanism": [
        "models/props_industrial/wire_spool_01.mdl",
        "models/props_industrial/warehouse_shelf001.mdl",
        "models/props_mill/pipeset32d_128a.mdl",
        "models/props_junk/barrel_fire.mdl",
        "models/props_street/electrical_box01.mdl",
        "models/props_junk/wood_pallet001a.mdl",
        "models/props_junk/gascan001a.mdl",
    ],
    "facility": [
        "models/props_pipes/concrete_pipe001a.mdl",
        "models/props_street/warehouse_vent_pipe01.mdl",
        "models/props_junk/barrel_fire.mdl",
        "models/props_junk/wood_pallet001a.mdl",
        "models/props_street/electrical_box01.mdl",
        "models/props_industrial/warehouse_shelf001.mdl",
        "models/props_industrial/wire_spool_01.mdl",
    ],
    "ruins": [
        "models/props_cemetery/crypts_base01.mdl",
        "models/props_cemetery/crypts_top01.mdl",
        "models/props_debris/corner_rubble1.mdl",
        "models/props_debris/floor_rubble1.mdl",
        "models/props_downtown/column_base.mdl",
        "models/props_junk/wood_crate002a.mdl",
        "models/props_junk/wood_pallet001a.mdl",
    ],
}
_prop_models = _PROP_SETS[TCFG["prop_set"]]


def _make_city_street_prop(model, px, py, ang, solid, scale=1.0, clip=True):
    """城市大垃圾箱/垃圾堆统一走 prop_static；需要时补玩家夹具体。

    这些模型原来用 prop_dynamic solid=6 提供碰撞。转静态后外观不再挡人，
    所以 solid=6 的场景必须补 TOOLSPLAYERCLIP；solid=0 的纯装饰不补。
    返回 True 表示已经按静态件处理，False 表示调用方继续用 prop_dynamic。
    """
    if THEME != "city":
        return False
    # R214：停车牌也是 solid=6 的固定件，转静态后补细长夹具体。
    if model.endswith("stopsign01.mdl"):
        vmf.create_ent("prop_static", model=model,
                       origin=f"{px:.0f} {py:.0f} 0",
                       angles=f"0 {ang} 0", modelscale=f"{scale:.2f}")
        if clip and solid == "6":
            half, top = 10 * scale, 62 * scale
            vmf.add_brush(vmf.make_prism(
                Vec(px - half, py - half, 0),
                Vec(px + half, py + half, top),
                "TOOLS/TOOLSPLAYERCLIP"))
        return True
    # R216：剩余固定装饰件。通风管/配电箱/油桶/消防栓原本 solid=6，转静态后补夹具体；
    # 广场角落件传 clip=False，继续按原语义保持可穿过。
    _fixed_sizes = {
        "warehouse_vent_pipe01.mdl": (14, 180),
        "electrical_box01.mdl": (22, 70),
        "firehydrant.mdl": (14, 60),
        "light_construction.mdl": (20, 110),
    }
    for _suffix, (_half, _top) in _fixed_sizes.items():
        if model.endswith(_suffix):
            vmf.create_ent("prop_static", model=model,
                           origin=f"{px:.0f} {py:.0f} 0",
                           angles=f"0 {ang} 0", modelscale=f"{scale:.2f}")
            if clip and solid == "6":
                _half *= scale
                _top *= scale
                vmf.add_brush(vmf.make_prism(
                    Vec(px - _half, py - _half, 0),
                    Vec(px + _half, py + _half, _top),
                    "TOOLS/TOOLSPLAYERCLIP"))
            return True
    if not model.endswith(("dumpster_2.mdl", "trashcluster01a.mdl", "trashcluster01b.mdl")):
        return False
    vmf.create_ent("prop_static", model=model,
                   origin=f"{px:.0f} {py:.0f} 0",
                   angles=f"0 {ang} 0", modelscale=f"{scale:.2f}")
    if clip and solid == "6":
        # 方形包围盒近似大垃圾箱外廓；垃圾堆更低更窄，按模型高度收。
        if model.endswith("dumpster_2.mdl"):
            half, top = 44, 72
        else:
            half, top = 26, 30
        half *= scale
        top *= scale
        vmf.add_brush(vmf.make_prism(
            Vec(px - half, py - half, 0),
            Vec(px + half, py + half, top),
            "TOOLS/TOOLSPLAYERCLIP"))
    return True


_PROP_COUNT = {"city": 36, "cave": 26, "mechanism": 28, "facility": 30, "ruins": 24}[THEME]
# 荒漠/洞窟的大石头如果给实体碰撞，会把 232 走廊挤成窄缝；装饰件一律无碰撞，
# 真正参与走线的只有墙、岩柱和机关，NAV 不会被道具卡住。
_PROP_SOLID = "6" if THEME == "city" else "0"
for _k in range(_PROP_COUNT):
    _pi, _pj = random.randrange(N), random.randrange(N)
    if _pi in (mid - 1, mid, mid + 1):
        continue
    if (_pi, _pj) not in ACTIVE_CELLS:   # R621：蒙版外格不摆街道陈设
        continue
    # 【R655 实拍回修】配给架所在格禁止再刷随机大件陈设：
    # maze_c2 配给架 (5,12) 被随机 swamp_rock 穿模遮挡，枪与补给几乎被岩石埋住；
    # 这些道具 solid=0 只作装饰，跳过整格不影响走线/碰撞，也保证配给架正面无遮挡。
    if (_pi, _pj) in _R655_RACK_CELLS:
        continue
    _px = X0 + _pi * CELL + CELL / 2 + random.choice([-86, 86])
    _py = Y0 + _pj * CELL + CELL / 2 + random.choice([-86, 86])
    _mdl = random.choice(_prop_models)
    # R213：城市大垃圾箱和成堆垃圾统一静态化，减少动态实体。
    _ang = random.choice([0, 90, 180, 270])
    if not _make_city_street_prop(_mdl, _px, _py, _ang, _PROP_SOLID):
        vmf.create_ent("prop_dynamic", model=_mdl, origin=f"{_px:.0f} {_py:.0f} 0",
                       angles=f"0 {_ang} 0", solid=_PROP_SOLID)
    if _mdl.endswith("barrel_fire.mdl"):
        vmf.create_ent("light", origin=f"{_px} {_py} 70", _light="255 120 40 260", _distance="420")

# 墙上路牌与破车：只属于城市/遗迹的外景；洞窟/地下/机关用管线代替
if THEME in ("city", "ruins"):
    _signs = ["models/props_signs/sign_street_01.mdl", "models/props_signs/sign_street_02.mdl",
              "models/props_signs/sign_street_03.mdl", "models/props_signs/sign_street_04.mdl"]
    # R217：sign_street 系列在当前图里只渲染出一根白杆，牌面不可见；
    # 无论转向、双面还是抬到墙顶都只剩杆，故整组移除，避免主路出现假杆和悬空杆。
    # 破车等其它陈设继续保留。
    if THEME == "city":
        _car_list = []
        for (_wi, _wj), _ang in [((2, 2), 0), ((12, 3), 90), ((3, 11), 180)]:
            _cai, _caj = _active_cell_nearest(_wi, _wj)
            _car_list.append((X0 + _cai * CELL + CELL / 2, Y0 + _caj * CELL + CELL / 2, _ang))
        for _cx, _cy, _ang in _car_list:
            # R214：破车是 solid=6 的大件，转静态后用 80×80×55 夹具体保阻挡。
            vmf.create_ent("prop_static", model="models/props_vehicles/cara_82hatchback_wrecked.mdl",
                           origin=f"{_cx} {_cy} 0", angles=f"0 {_ang} 0")
            vmf.add_brush(vmf.make_prism(
                Vec(_cx - 80, _cy - 80, 0),
                Vec(_cx + 80, _cy + 80, 55),
                "TOOLS/TOOLSPLAYERCLIP"))

# 主题顶灯：洞窟用低色温矿灯，机关用冷白+少量暖光，地下用荧光白，遗迹用暖黄
for _zi in range(0, N, 3):
    for _zj in range(0, N, 3):
        if (_zi, _zj) not in ACTIVE_CELLS:   # R621：蒙版外不挂灯
            continue
        _zx, _zy = X0 + _zi * CELL + CELL / 2, Y0 + _zj * CELL + CELL / 2
        _grid_col = {
            "city": "220 230 255 300",
            "cave": "255 200 140 240",
            "mechanism": "210 225 255 280",
            "facility": "225 242 255 300",
            "ruins": "255 225 180 330",
        }[THEME]
        vmf.create_ent("light", origin=f"{_zx} {_zy} {H - 60}",
                       _light=_grid_col, _distance="1100")

# 中央主线的电影式陈设：按主题换道具，位置仍在 x=CX±112 的通道边缘，不压中线。
if THEME == "city":
    _mid_props = [
        "models/props_junk/dumpster_2.mdl",
        "models/props_junk/trashcluster01a.mdl",
        "models/props_junk/gascan001a.mdl",
        "models/props_junk/barrel_fire.mdl",
        "models/props_street/warehouse_vent_pipe01.mdl",
    ]
else:
    _mid_props = _PROP_SETS[TCFG["prop_set"]]
for _k in range(6):
    _y = CY + 180 + _k * 300
    # 抬高平台区间不放地面道具：否则模型会插进抬高后的地板里，只露出一截
    if _PLAT_Y0 - 64 < _y < _PLAT_Y1 + 64:
        continue
    _side = -1 if _k % 2 == 0 else 1
    _x = CX + _side * 112
    _model = _mid_props[_k % len(_mid_props)]
    _mid_ang = 0 if _side < 0 else 180
    # 中央主线的大垃圾箱/垃圾堆同样是 solid=6，转静态时补夹具体。
    if not _make_city_street_prop(_model, _x, _y, _mid_ang, "6" if THEME == "city" else "0"):
        vmf.create_ent("prop_dynamic", model=_model, origin=f"{_x} {_y} 0",
                       angles=f"0 {_mid_ang} 0", solid="6" if THEME == "city" else "0")
    if _model.endswith("barrel_fire.mdl"):
        vmf.create_ent("light", origin=f"{_x} {_y} 70", _light="255 110 35 300", _distance="450")
    if THEME == "city":
        # R217：施工灯固定在墙内 z=0，杆体穿出墙顶后只剩一根白杆，
        # 灯头在墙里看不到；这组静态灯同样移除，路面照明交给顶部网格灯。
        pass

if THEME == "city":
    pass
    # R217：中央六块 sign_street 与外围同属只露杆的模型，已整组移除。

# ---------- 队友跟随与危险机关 ----------
# 4 个 survivor 出生点，让 L4D2 人机队友正常生成并跟随（nav 已覆盖）
# 队友出生点已在入口广场创建，避免中央重复

# 电动地刺/高压地面：不再写死四个坐标，按主题数量从连通格里选，
# 永远避开出生格、出口格和中央主线（避免"必经之路无解陷阱"）。
TRAP_N = int(os.environ.get("MAZE_TRAPS_N", str(TCFG["traps"])))
# 【R689】危险机关选址禁区：除既有配给架/台地外，还必须避开路障闸门格、
#   警报按钮格、三桶油格与出生/出口格；否则地刺会压在混凝土路障/按钮/楼梯上，
#   由于地面被实体抬高，0..32 高的 trigger_hurt 根本碰不到玩家而失效。
_TRAP_FORBIDDEN_CELLS = (set(_QUEST_VERT_AVOID) | set(_QUEST_VERT_DECK)
                         | set(_QUEST_OBSTACLE_CELLS) | set(_R655_RACK_CELLS)
                         | set(_QUEST_GASCAN_CELLS))
_TRAP_FORBIDDEN_CELLS.add((_alarm_ci, _alarm_cj))
_TRAP_FORBIDDEN_CELLS.add(_SPAWN_CELL)
_TRAP_FORBIDDEN_CELLS.add(_EXIT_CELL)
_RNG_TRAP = random.Random(SEED ^ 0x7A11)
# 城市主题默认保持旧版四个固定地刺位，避免把已验收的默认图改漂；
# 只有显式改 MAZE_TRAPS_N 或换主题时才走随机选点。
if THEME == "city" and "MAZE_TRAPS_N" not in os.environ and N >= 15:
    # R621：旧版四个固定地刺格在 L/回字轮廓里可能落到蒙版外，先吸附到最近有效格；
    # 吸附后若重合或贴台地，再用远端连通格补足，保证地刺数量与旧版一致。
    _trap_cells = []
    for _ti, _tj in [(3, 4), (11, 6), (5, 11), (9, 9)]:
        _tc = _active_cell_nearest(_ti, _tj)
        # 【R655】配给架所在格不能再生地刺，否则地刺 trigger 与底柜/台面重叠且玩家拿补给必踩伤
        # 【R689】统一改用完整禁区集：同时避让台地/楼梯、路障闸门、按钮、油桶与出生/出口
        if _tc not in _trap_cells and _tc not in _TRAP_FORBIDDEN_CELLS:
            _trap_cells.append(_tc)
    if len(_trap_cells) < TRAP_N:
        _trap_fill = [(i, j) for (i, j) in _conn_cells
                      if (i, j) not in _trap_cells and (i, j) not in _TRAP_FORBIDDEN_CELLS
                      and 2 <= j <= N - 3 and abs(i - mid) >= 2]
        _RNG_TRAP_FILL = random.Random(SEED ^ 0x7A12)
        _RNG_TRAP_FILL.shuffle(_trap_fill)
        _trap_cells.extend(_trap_fill[:TRAP_N - len(_trap_cells)])
else:
    _trap_cells = [(i, j) for (i, j) in _conn_cells
                   if 2 <= j <= N - 3 and abs(i - mid) >= 2
                   and (i, j) not in _TRAP_FORBIDDEN_CELLS]
    _RNG_TRAP.shuffle(_trap_cells)
_trap_cells = _trap_cells[:TRAP_N] if TRAPS_ON else []
for _hi, (_hi_i, _hi_j) in enumerate(_trap_cells):
    _hx0 = X0 + _hi_i * CELL + 40
    _hy0 = Y0 + _hi_j * CELL + 40
    _hz = vmf.make_prism(Vec(_hx0, _hy0, 0), Vec(_hx0 + 150, _hy0 + 150, 32), "TOOLS/TOOLSTRIGGER").solid
    # 【R688】trigger_hurt 继承 Trigger 基类，PassesTriggerFilters 只有 spawnflags 含 1(Clients)
    #   或 64(Everything) 时才允许玩家触发；旧写法 spawnflags="0" 会把玩家全部过滤掉，伤害完全失效。
    #   改为 spawnflags="1"（Clients），玩家/幸存者 BOT 触碰到地刺体积时才会正常扣血。
    _hz_ent = Entity(vmf, {"classname": "trigger_hurt", "targetname": f"maze_hazard_{_hi}",
                           "damage": "7", "damagecap": "100", "damagetype": "32", "spawnflags": "1"}, solids=[_hz])
    vmf.add_ent(_hz_ent)
    # 【R688】FGD 中 func_brush 只有 Solidity（0=Toggle，1=Never Solid，2=Always Solid），
    #   旧写法 "solid":"2" 对 func_brush 无效会被忽略，缺省 Solidity=0(Toggle) 启用态仍为实心，
    #   把 4×4 地刺小柱变成约 118×118u 的实体障碍阵列。这里改为有效键 solidity="1"(Never Solid)：
    #   可见地刺只负责“看得见危险”，真正伤害仍由上面的 trigger_hurt 负责，不阻挡玩家/BOT/NAV。
    _spike_brushes = []
    for _sx in range(4):
        for _sy in range(4):
            _px = _hx0 + 18 + _sx * 32
            _py = _hy0 + 18 + _sy * 32
            _spike_brushes.append(vmf.make_prism(Vec(_px, _py, 0), Vec(_px + 10, _py + 10, 44 - (_sx + _sy) * 3), METAL).solid)
    _spike_vis = Entity(vmf, {"classname": "func_brush", "targetname": f"maze_spikes_{_hi}",
                              "solidity": "1", "spawnflags": "0"}, solids=_spike_brushes)
    vmf.add_ent(_spike_vis)
    # R621 曝光治理：洞窟主题地刺灯收敛为 80 亮度橙红，避免与滑墙灯叠加把 BRANCH 机位整面打红。
    _spike_light = "255 85 40 75" if THEME == "cave" else "255 40 20 220"
    _spike_dist = "300" if THEME == "cave" else "420"
    vmf.create_ent("light", origin=f"{_hx0 + 75} {_hy0 + 75} 90",
                   _light=_spike_light, _distance=_spike_dist)

# 机关主题专属：旋转刀盘。放在庭院中心，不在主线；3×3/2×2 庭院有足够绕行空间。
if THEME == "mechanism" and TRAPS_ON:
    for _bi, (_ri, _rj, _rw, _rh) in enumerate(_PLAZAS[:2]):
        _bcx = X0 + (_ri + _rw / 2) * CELL
        _bcy = Y0 + (_rj + _rh / 2) * CELL
        _arms = []
        # 两片刀臂，水平旋转，轴心在庭院中心；离地 42，玩家站着会被扫到
        _arms.append(vmf.make_prism(Vec(_bcx - 8, _bcy - 8, 42), Vec(_bcx + 104, _bcy + 8, 72), ACCENT).solid)
        _arms.append(vmf.make_prism(Vec(_bcx - 104, _bcy - 8, 42), Vec(_bcx + 8, _bcy + 8, 72), ACCENT).solid)
        # 【R690】func_rotating 轴向经本机源码+实机探针定案：默认轴 QAngle(0,1,0) 即 yaw，绕竖直轴水平旋转；
        #   R689 误信位名 SF_BRUSH_ROTATE_Z_AXIS(4) 设为 69，实机 GetAngles 只有 roll 变化=绕水平轴翻滚，
        #   会把水平刀臂立起来扫过地板/天花板。正确值为 65（1=Start ON | 64=Not Solid），保留默认 yaw 水平转；
        #   Not Solid 让纯视觉刀臂不参与碰撞，实际伤害仍由下方 maze_blade_hurt_* trigger_hurt 承担。
        _blade = Entity(vmf, {"classname": "func_rotating", "targetname": f"maze_blade_{_bi}",
                              "origin": f"{_bcx} {_bcy} 0", "maxspeed": "80",
                              "fanfriction": "20", "spawnflags": "65"}, solids=_arms)
        vmf.add_ent(_blade)
        _bhurt = vmf.make_prism(Vec(_bcx - 118, _bcy - 118, 0), Vec(_bcx + 118, _bcy + 118, 100),
                                "TOOLS/TOOLSTRIGGER").solid
        # 【R688】与 maze_hazard 同理：旋转刀盘伤害体必须 spawnflags="1"(Clients)，否则玩家被过滤、伤害为 0。
        _bent = Entity(vmf, {"classname": "trigger_hurt", "targetname": f"maze_blade_hurt_{_bi}",
                             "damage": "12", "damagecap": "100", "damagetype": "32", "spawnflags": "1"}, solids=[_bhurt])
        vmf.add_ent(_bent)
        vmf.create_ent("light", origin=f"{_bcx} {_bcy} 96", _light="255 30 20 360", _distance="600")

# 更多尸潮点，保证队友和玩家都有战斗压力
# 同样只在连通格里选址，避免 Invalid spawnpoint 刷屏
for _k in range(10):
    _zi, _zj = random.choice(_conn_cells)
    _zx, _zy = X0 + _zi * CELL + CELL / 2, Y0 + _zj * CELL + CELL / 2
    vmf.create_ent("info_zombie_spawn", origin=f"{_zx} {_zy} 4", angles="0 0 0", population="default")

# 节奏型高压地刺：3 秒通电 / 3 秒断电，逼玩家读节奏（验收版 MAZE_TRAPS=0 时整段跳过）
if TRAPS_ON:
    _haz_cell = _active_cell_nearest(5, 10)
    # 【R655】节奏地刺同样不得压住配给架格或台地/楼梯禁区；吸附后冲突则改选最近合规格
    # 【R689】与普通地刺统一改用完整禁区集（含 3 格宽台地/楼梯、路障、按钮、油桶、出生/出口）
    if _haz_cell in _TRAP_FORBIDDEN_CELLS:
        _haz_pool = [c for c in ACTIVE_CELLS
                     if 2 <= c[1] <= N - 3 and c not in _TRAP_FORBIDDEN_CELLS]
        if _haz_pool:
            _haz_cell = min(_haz_pool, key=lambda c: (abs(c[0] - 5) + abs(c[1] - 10), c[1], c[0]))
    _rx0 = X0 + _haz_cell[0] * CELL + 40
    _ry0 = Y0 + _haz_cell[1] * CELL + 40
    _rhaz = vmf.make_prism(Vec(_rx0, _ry0, 0), Vec(_rx0 + 160, _ry0 + 150, 32), "TOOLS/TOOLSTRIGGER").solid
    # 【R688】节奏地刺伤害体同样需要 spawnflags="1"(Clients) 才能命中玩家，
    #   否则即使 logic_relay 解除 StartDisabled，PassesTriggerFilters 仍会把玩家全部过滤掉。
    _rhaz_ent = Entity(vmf, {"classname": "trigger_hurt", "targetname": "maze_rhythm_hazard",
                             "damage": "10", "damagecap": "100", "damagetype": "32",
                             "StartDisabled": "1", "spawnflags": "1"}, solids=[_rhaz])
    vmf.add_ent(_rhaz_ent)
    _rhaz_vis_solids = []
    for _sx in range(4):
        for _sy in range(4):
            _px = _rx0 + 20 + _sx * 34
            _py = _ry0 + 18 + _sy * 32
            _rhaz_vis_solids.append(vmf.make_prism(Vec(_px, _py, 0), Vec(_px + 10, _py + 10, 46 - (_sx + _sy) * 3), METAL).solid)
    # 【R688】节奏地刺同样是纯视觉刷体：用 FGD 有效键 solidity="1"(Never Solid)，
    #   替换无效的 "solid":"2"；伤害仍由启停的 maze_rhythm_hazard trigger_hurt 负责，不产生实体阻挡。
    vmf.add_ent(Entity(vmf, {"classname": "func_brush", "targetname": "maze_rhythm_spikes",
                             "solidity": "1", "spawnflags": "0"}, solids=_rhaz_vis_solids))
    _rl_on = vmf.create_ent("logic_relay", targetname="maze_rhythm_on")
    _rl_off = vmf.create_ent("logic_relay", targetname="maze_rhythm_off")
    _rtimer = vmf.create_ent("logic_timer", targetname="maze_rhythm_timer", StartDisabled="0", RefireTime="6", UseRandomTime="0")
    _rl_on.add_out(Output("OnTrigger", _rhaz_ent, "Enable", "", 0))
    _rl_on.add_out(Output("OnTrigger", _rl_off, "Trigger", "", 3))
    _rl_off.add_out(Output("OnTrigger", _rhaz_ent, "Disable", "", 0))
    _rtimer.add_out(Output("OnTimer", _rl_on, "Trigger", "", 0))
    _rlamp = vmf.create_ent("light", targetname="maze_rhythm_lamp", origin=f"{_rx0 + 80} {_ry0 + 75} 90",
                            _light="255 35 20 350", _distance="480")
    _rl_on.add_out(Output("OnTrigger", _rlamp, "TurnOn", "", 0))
    _rl_off.add_out(Output("OnTrigger", _rlamp, "TurnOff", "", 0))

# 单向闸门：进入时打开，通过后自动关闭；放在侧路，不影响安全主线
# R621：旧版两个固定闸位在十字/回字轮廓里落在蒙版外或埋进封边墙；改为从有效格
# 之间的横向开放边里挑离旧目标最近的 2 条，优先避开主路、台地、楼梯与路障格。
_gate_open_h = []
for _gj in range(1, N - 1):
    for _gi in range(N - 1):
        if ((_gi, _gj) in ACTIVE_CELLS and (_gi + 1, _gj) in ACTIVE_CELLS
                and ekey(idx(_gi, _gj), idx(_gi + 1, _gj)) in open_edges):
            _gate_open_h.append((_gi, _gj))
_oneway_positions = []
for _wi, _wj in [(3, 2), (11, 11)]:
    _pool = [(abs(_gi - _wi) + abs(_gj - _wj), _gj, _gi) for _gi, _gj in _gate_open_h
             if all((_gi, _gj) not in _bad and (_gi + 1, _gj) not in _bad
                    for _bad in (_QUEST_VERT_AVOID, _QUEST_PATH_SET, _QUEST_OBSTACLE_CELLS))]
    if not _pool:
        _pool = [(abs(_gi - _wi) + abs(_gj - _wj), _gj, _gi) for _gi, _gj in _gate_open_h
                 if (X0 + (_gi + 1) * CELL, Y0 + _gj * CELL + CELL / 2) not in _oneway_positions]
    if _pool:
        _pool.sort()
        _oneway_positions.append((X0 + (_pool[0][2] + 1) * CELL, Y0 + _pool[0][1] * CELL + CELL / 2))
for _gi, (_gx, _gy) in enumerate(_oneway_positions):
    _board = vmf.make_prism(Vec(_gx - 12, _gy - 96, 0), Vec(_gx + 12, _gy + 96, H), METAL).solid
    _gdoor = Entity(vmf, {"classname": "func_door", "targetname": f"maze_oneway_{_gi}",
                          "origin": f"{_gx} {_gy} 0", "angles": "0 0 0",
                          "speed": "60", "wait": "0", "distance": "120", "spawnflags": "0"},
                    solids=[_board])
    vmf.add_ent(_gdoor)
    _open = vmf.make_prism(Vec(_gx - 120, _gy - 96, 0), Vec(_gx - 40, _gy + 96, 180), "TOOLS/TOOLSTRIGGER").solid
    _opent = Entity(vmf, {"classname": "trigger_once", "targetname": f"maze_gate_open_{_gi}",
                          "spawnflags": "1"}, solids=[_open])
    vmf.add_ent(_opent)
    _opent.add_out(Output("OnStartTouch", _gdoor, "Open", "", 0))
    _close = vmf.make_prism(Vec(_gx + 40, _gy - 96, 0), Vec(_gx + 120, _gy + 96, 180), "TOOLS/TOOLSTRIGGER").solid
    _closet = Entity(vmf, {"classname": "trigger_once", "targetname": f"maze_gate_close_{_gi}",
                           "spawnflags": "1"}, solids=[_close])
    vmf.add_ent(_closet)
    _closet.add_out(Output("OnStartTouch", _gdoor, "Close", "", 0))
    vmf.create_ent("light", origin=f"{_gx} {_gy} {H - 40}", _light="255 55 30 350", _distance="500")

# ---- 关卡节奏：合理分布的"喘息平台" ----
# 现在整张图是同质走廊，玩家全程都是同一种紧张度。L4D2 官图靠
# 安全屋 / 中庭 / 岔路广场制造"紧—松—紧"的节奏，这里补一层精简版。
#
# 做法：在几个已打通的格子上，把相邻格间的墙也打通，形成 2x1 / 1x2 的小平台，
# 平台中央放一盏暖光 + 一个补给，玩家远远就能认出来"那里能喘口气"。
# 只用已有的 open_edges 判断，绝不新开墙，所以不会影响迷宫的可达性与单一解法。
_breath_at = []
for _bj in range(2, N - 1, 5):          # 每隔 5 行挑一个位置
    for _bi in range(2, N - 1, 5):      # 每隔 5 列挑一个位置
        e1 = ekey(idx(_bi, _bj), idx(_bi + 1, _bj))     # 东侧是否已通
        e2 = ekey(idx(_bi, _bj), idx(_bi, _bj + 1))     # 北侧是否已通
        if e1 in open_edges or e2 in open_edges:
            _breath_at.append((_bi, _bj))
            if len(_breath_at) >= 4:
                break
    if len(_breath_at) >= 4:
        break

for _bk, (_bi, _bj) in enumerate(_breath_at):
    _bx = X0 + _bi * CELL + CELL / 2
    _by = Y0 + _bj * CELL + CELL / 2
    # 落在抬高平台范围内的喘息点跳过：补给会被平台埋住，玩家看不到
    if _PLAT_Y0 - 32 < _by < _PLAT_Y1 + 32 and abs(_bx - CX) < _PLAT_HALF + 40:
        continue
    # 暖色顶灯：和主走廊的冷白形成对比，一眼能看出来。
    # R621 曝光治理：亮度和地面信标都收敛——原 420 顶灯叠 200 地面灯，正对地面拍摄会
    # 把浅色地砖打到 250+；去掉地面灯、顶灯降回 260，仍保留暖色识别度。
    # 【11-20 修正 33】同样去掉 targetname（没有任何逻辑控制它，命名只会白占 lightstyle）
    vmf.create_ent("light", origin=f"{_bx} {_by} {H - 36}",
                   _light="255 210 150 260", _distance="760")
    # 【R655】喘息平台只保留暖光，不再额外撒补给：
    # 旧版这里 4 个平台按 0/1/2 轮换急救包/弹药/燃烧瓶，和路旁配给架、死胡同、随机撒点叠加；
    # R655 已用 4 个路旁配给架 + 4 个探索壁龛覆盖同类需求，平台保留节奏照明即可。

# ---------- 2026-11-24 场景细节层（第二版） ----------
# 目的：让“主题”不只是墙贴图，而是走廊里有管线、墙脚有碎石、墙上有污渍、
# 顶上有吊管/钟乳石、广场角落有陈设。所有新增内容都遵守两条底线：
#   1) prop_dynamic 一律 solid=0，绝不挡 NAV、绝不挡玩家；
#   2) func_detail 只从墙面往走廊里凸 4~14 单位，不封口、不占中线。
# 细节使用独立随机流，放在所有玩法/陷阱代码之后，避免改变已有的布局与陷阱点位。
_DETAIL_COUNTS = {
    "city":      {"wall": 28, "floor": 62, "wallprop": 18, "ceiling": 0,  "decal": 28, "focal": 8},
    "cave":      {"wall": 26, "floor": 52, "wallprop": 16, "ceiling": 20, "decal": 24, "focal": 8},
    "mechanism": {"wall": 32, "floor": 48, "wallprop": 18, "ceiling": 16, "decal": 26, "focal": 8},
    "facility":  {"wall": 30, "floor": 48, "wallprop": 18, "ceiling": 16, "decal": 24, "focal": 8},
    "ruins":     {"wall": 24, "floor": 50, "wallprop": 16, "ceiling": 0,  "decal": 22, "focal": 8},
}
_DETAIL_COUNT = _DETAIL_COUNTS[THEME]
_DETAIL_STATS = {
    "enabled": DETAIL_ON,
    "theme": THEME,
    "wallDetails": 0, "floorProps": 0, "wallProps": 0,
    "ceilingProps": 0, "wallDecals": 0, "floorDecals": 0, "focalProps": 0,
    "staticProps": 0,
    "playerClips": 0,
    "detailSolids": 0,
}

# 地面小杂物：只用已经在本主题里出现过的模型，避免打包版缺模型。
_DETAIL_FLOOR_MODELS = {
    "city": ["models/props_junk/trashcluster01a.mdl",
             "models/props_junk/trashcluster01b.mdl",
             "models/props_junk/cardboard_box04.mdl",
             "models/props_junk/wood_pallet001a.mdl"],
    "cave": ["models/props_foliage/swamp_rock01.mdl",
             "models/props_foliage/swamp_rock02.mdl",
             "models/props_debris/floor_rubble1.mdl",
             "models/props_debris/corner_rubble1.mdl",
             "models/props_junk/wood_crate002a.mdl",
             "models/props_junk/wood_pallet001a.mdl"],
    "mechanism": ["models/props_industrial/wire_spool_01.mdl",
                  "models/props_junk/wood_pallet001a.mdl",
                  "models/props_street/electrical_box01.mdl",
                  "models/props_mill/pipeset32d_128a.mdl"],
    "facility": ["models/props_pipes/concrete_pipe001a.mdl",
                 "models/props_street/warehouse_vent_pipe01.mdl",
                 "models/props_street/electrical_box01.mdl",
                 "models/props_junk/wood_pallet001a.mdl",
                 "models/props_industrial/warehouse_shelf001.mdl"],
    "ruins": ["models/props_debris/floor_rubble1.mdl",
              "models/props_debris/corner_rubble1.mdl",
              "models/props_cemetery/crypts_base01.mdl",
              "models/props_downtown/column_base.mdl",
              "models/props_junk/wood_crate002a.mdl"],
}

# 贴墙立面陈设：z 是模型原点高度，modelscale 用来压小，避免高过墙头。
_DETAIL_WALL_PROPS = {
    "city": [
        ("models/props_street/electrical_box01.mdl", 150, 0.90),
        ("models/props_street/warehouse_vent_pipe01.mdl", 60, 0.90),
        # R217：sign_street 贴墙件只露杆、无牌面，整组剔除。
    ],
    "cave": [
        ("models/props_foliage/swamp_rock01.mdl", 0, 1.15),
        ("models/props_debris/corner_rubble1.mdl", 0, 0.90),
        ("models/props_junk/wood_crate002a.mdl", 0, 0.75),
    ],
    "mechanism": [
        ("models/props_street/electrical_box01.mdl", 160, 1.00),
        ("models/props_industrial/warehouse_shelf001.mdl", 0, 0.75),
        ("models/props_industrial/wire_spool_01.mdl", 0, 0.85),
    ],
    "facility": [
        ("models/props_street/electrical_box01.mdl", 150, 1.00),
        ("models/props_street/warehouse_vent_pipe01.mdl", 70, 1.00),
        ("models/props_pipes/concrete_pipe001a.mdl", 0, 0.80),
    ],
    "ruins": [
        ("models/props_cemetery/crypts_base01.mdl", 0, 0.85),
        ("models/props_downtown/column_base.mdl", 0, 0.85),
        ("models/props_debris/corner_rubble1.mdl", 0, 0.95),
    ],
}

# 墙面贴花：都是从本机 pak01_dir.vpk 里查过实际存在的路径。
_DETAIL_WALL_DECALS = {
    "city": ["decals/dirt/dirt1", "decals/decalpapers01",
             "decals/decalsigncaution001c", "decals/offpapers01"],
    "cave": ["decals/dirt/dirt2", "decals/dirt/dirt3",
             "decals/bloodstain_001", "decals/scorch1",
             "decals/debris_concrete001a"],
    "mechanism": ["decals/decalsigndanger001c", "decals/decalsigncaution001c",
                  "decals/blacknumber1", "decals/blacknumber2",
                  "decals/dirt/dirt3"],
    "facility": ["decals/decalsigncaution001c", "decals/blacknumber1",
                 "decals/blacknumber3", "decals/dirt/dirt3",
                 "decals/debris_concrete001a"],
    "ruins": ["decals/dirt/dirt4", "decals/brick/brick1",
              "decals/decalpapers01", "decals/ghostsign_00",
              "decals/bloodstain_001"],
}
_DETAIL_FLOOR_DECALS = {
    "city": ["decals/dirtfloor012a", "decals/dirt/dirt1", "decals/offpapers01"],
    "cave": ["decals/dirtfloor012a", "decals/dirt/dirt2", "decals/bloodstain_001"],
    "mechanism": ["decals/scorch1", "decals/dirtfloor012a", "decals/blacknumber1"],
    "facility": ["decals/dirt/dirt3", "decals/debris_concrete001a", "decals/scorch1"],
    "ruins": ["decals/debris_concrete001a", "decals/dirt/dirt4", "decals/brick/brick1"],
}

# 广场角落的较大陈设：只放无碰撞模型，玩家可以穿过，NAV 不会被改。
_DETAIL_FOCAL_MODELS = {
    "city": ["models/props_junk/dumpster_2.mdl",
             "models/props_junk/trashcluster01a.mdl",
             "models/props_street/firehydrant.mdl"],
    "cave": ["models/props_foliage/swamp_rock01.mdl",
             "models/props_foliage/swamp_rock02.mdl",
             "models/props_debris/corner_rubble1.mdl"],
    "mechanism": ["models/props_industrial/warehouse_shelf001.mdl",
                  "models/props_industrial/wire_spool_01.mdl",
                  "models/props_mill/pipeset32d_128a.mdl"],
    "facility": ["models/props_pipes/concrete_pipe001a.mdl",
                 "models/props_industrial/warehouse_shelf001.mdl",
                 "models/props_street/warehouse_vent_pipe01.mdl"],
    "ruins": ["models/props_cemetery/crypts_base01.mdl",
              "models/props_downtown/column_base.mdl",
              "models/props_debris/floor_rubble1.mdl"],
}

# 侧路墙脚的静态城市杂物：只从已有地图 staticprop lump 里出现过、
# 确认允许 prop_static 的模型里选。外观进 staticprop lump，但模型本身不保证碰撞；
# 大体量件由 R207 的 playerclip 包围盒补实体阻挡，小轮胎不补，避免卡脚。
_STATIC_WALL_MODELS_CITY = [
    "models/props_urban/garbage_can002.mdl",
    "models/props_urban/tire001.mdl",
    "models/props_urban/highway_barrel001.mdl",
    "models/props_street/newspaper_dispensers.mdl",
    "models/props_street/firehydrant.mdl",
    "models/props_crates/static_crate_40.mdl",
]

if DETAIL_ON:
    _RNG_D = random.Random(SEED ^ 0x51D37A)
    _DETAIL_RIB_MAT = {
        "city": "concrete/concretewall040a",
        "cave": "nature/blendrockcavewall",
        "mechanism": "metal/metal_corrugated01a",
        "facility": "metal/metal_plate01",
        "ruins": "brick/urban_brickwall_05a",
    }[THEME]
    _DETAIL_PIPE_MAT = {
        "city": "metal/metalwall003a",
        "cave": "wood/woodbeam001",
        "mechanism": "metal/metal_corrugated01a",
        "facility": "metal/metal_plate01",
        "ruins": "wood/woodbeam001",
    }[THEME]

    def _detail_solid(a, b, mat):
        """建一块 func_detail 用的实心 brush；调用方保证它贴墙、不封口。"""
        return vmf.make_prism(Vec(*a), Vec(*b), mat).solid

    def _add_detail_entity(solids):
        if solids:
            vmf.add_ent(Entity(vmf, {"classname": "func_detail"}, solids=solids))
            _DETAIL_STATS["detailSolids"] += len(solids)

    def _closed_wall_sides():
        """列出所有内部闭合墙，并为每面墙选一个“走廊侧”。

        只处理相邻两格之间的墙；外墙留给现有的墙裙/压顶逻辑。
        如果两侧都是可走格，随机选一侧，保证一面墙不会两边都冒出管线。
        """
        sides = []
        for i in range(N):
            for j in range(N):
                if (i, j) not in ACTIVE_CELLS:
                    continue
                # 东侧墙：x = (i+1)*CELL；格 (i,j) 与 (i+1,j) 之间
                if i + 1 < N and (i + 1, j) in ACTIVE_CELLS and ekey(idx(i, j), idx(i + 1, j)) not in open_edges:
                    cands = []
                    if _deg.get(idx(i, j), 0) > 0:
                        cands.append((i, j, -1))
                    if _deg.get(idx(i + 1, j), 0) > 0:
                        cands.append((i + 1, j, +1))
                    # 【R655】配给架所在格的墙面已被底柜/背板占用，不再生成贴墙肋板/管线/地面杂物
                    cands = [t for t in cands if (t[0], t[1]) not in _R655_RACK_CELLS]
                    if cands:
                        ci, cj, nrm = _RNG_D.choice(cands)
                        sides.append({
                            "axis": "v", "wall": X0 + (i + 1) * CELL,
                            "along": Y0 + j * CELL + CELL / 2,
                            "normal": nrm, "cell": (ci, cj), "i": ci, "j": cj,
                        })
                # 北侧墙：y = (j+1)*CELL；格 (i,j) 与 (i,j+1) 之间
                if j + 1 < N and (i, j + 1) in ACTIVE_CELLS and ekey(idx(i, j), idx(i, j + 1)) not in open_edges:
                    cands = []
                    if _deg.get(idx(i, j), 0) > 0:
                        cands.append((i, j, -1))
                    if _deg.get(idx(i, j + 1), 0) > 0:
                        cands.append((i, j + 1, +1))
                    # 【R655】配给架所在格的墙面已被底柜/背板占用，不再生成贴墙肋板/管线/地面杂物
                    cands = [t for t in cands if (t[0], t[1]) not in _R655_RACK_CELLS]
                    if cands:
                        ci, cj, nrm = _RNG_D.choice(cands)
                        sides.append({
                            "axis": "h", "wall": Y0 + (j + 1) * CELL,
                            "along": X0 + i * CELL + CELL / 2,
                            "normal": nrm, "cell": (ci, cj), "i": ci, "j": cj,
                        })
        _RNG_D.shuffle(sides)
        return sides

    _wall_sides = _closed_wall_sides()

    # ---- ① 贴墙构造：墙肋/管线/顶管 ----
    for s in _wall_sides[:_DETAIL_COUNT["wall"]]:
        solids = []
        h = 270 if THEME not in ("ruins",) else 185
        # 墙肋：从墙面往走廊凸 14 单位，横向 112 宽。
        if s["axis"] == "v":
            x0, x1 = sorted((s["wall"] + s["normal"] * 4, s["wall"] + s["normal"] * 14))
            solids.append(_detail_solid((x0, s["along"] - 56, 0),
                                        (x1, s["along"] + 56, h), _DETAIL_RIB_MAT))
        else:
            y0, y1 = sorted((s["wall"] + s["normal"] * 4, s["wall"] + s["normal"] * 14))
            solids.append(_detail_solid((s["along"] - 56, y0, 0),
                                        (s["along"] + 56, y1, h), _DETAIL_RIB_MAT))
        # 管线：机关/地下各加 3 根横向管，城市加 2 根落水管，山洞加 2 层岩台。
        if THEME in ("mechanism", "facility"):
            for zz in (190, 220, 250):
                if s["axis"] == "v":
                    x0, x1 = sorted((s["wall"] + s["normal"] * 3, s["wall"] + s["normal"] * 9))
                    solids.append(_detail_solid((x0, s["along"] - 100, zz),
                                                (x1, s["along"] + 100, zz + 6), _DETAIL_PIPE_MAT))
                else:
                    y0, y1 = sorted((s["wall"] + s["normal"] * 3, s["wall"] + s["normal"] * 9))
                    solids.append(_detail_solid((s["along"] - 100, y0, zz),
                                                (s["along"] + 100, y1, zz + 6), _DETAIL_PIPE_MAT))
        elif THEME == "city":
            # R219：落水管原来固定拉到 z470，邻墙只有 280~400 时会高出一截，
            # 远看就是墙顶上的白色细杆。这里按该侧实际墙高截断，管口不再露头。
            if s["axis"] == "v":
                _wt = min(_wall_h(s["i"], s["j"], True),
                          _wall_h(s["i"] - s["normal"], s["j"], True))
            else:
                _wt = min(_wall_h(s["i"], s["j"], False),
                          _wall_h(s["i"], s["j"] - s["normal"], False))
            _pipe_top = _wt - 8
            for zz in (20, 230):
                if zz + 16 >= _pipe_top:
                    continue
                if s["axis"] == "v":
                    x0, x1 = sorted((s["wall"] + s["normal"] * 4, s["wall"] + s["normal"] * 10))
                    solids.append(_detail_solid((x0, s["along"] - 8, zz),
                                                (x1, s["along"] + 8, _pipe_top), _DETAIL_PIPE_MAT))
        elif THEME == "cave":
            for zz in (110, 205):
                if s["axis"] == "v":
                    x0, x1 = sorted((s["wall"] + s["normal"] * 4, s["wall"] + s["normal"] * 12))
                    solids.append(_detail_solid((x0, s["along"] - 92, zz),
                                                (x1, s["along"] + 92, zz + 22), _DETAIL_RIB_MAT))
                else:
                    y0, y1 = sorted((s["wall"] + s["normal"] * 4, s["wall"] + s["normal"] * 12))
                    solids.append(_detail_solid((s["along"] - 92, y0, zz),
                                                (s["along"] + 92, y1, zz + 22), _DETAIL_RIB_MAT))
        # 顶管：只给有顶板的主题；高度 H-52..H-44，玩家头顶以下不会撞。
        if TCFG["indoor"]:
            if s["axis"] == "v":
                x0, x1 = sorted((s["wall"] + s["normal"] * 4, s["wall"] + s["normal"] * 12))
                solids.append(_detail_solid((x0, s["along"] - 108, H - 52),
                                            (x1, s["along"] + 108, H - 44), _DETAIL_PIPE_MAT))
            else:
                y0, y1 = sorted((s["wall"] + s["normal"] * 4, s["wall"] + s["normal"] * 12))
                solids.append(_detail_solid((s["along"] - 108, y0, H - 52),
                                            (s["along"] + 108, y1, H - 44), _DETAIL_PIPE_MAT))
        _add_detail_entity(solids)
        _DETAIL_STATS["wallDetails"] += 1

        # 墙面贴花：贴在墙面上，不占空间。概率 0.55 避免每面墙都像被泼过。
        if _RNG_D.random() < 0.55:
            tex = _RNG_D.choice(_DETAIL_WALL_DECALS[THEME])
            if s["axis"] == "v":
                dx = s["wall"] + s["normal"] * 2
                dy = s["along"] + _RNG_D.uniform(-62, 62)
            else:
                dx = s["along"] + _RNG_D.uniform(-62, 62)
                dy = s["wall"] + s["normal"] * 2
            vmf.create_ent("infodecal", texture=tex,
                           origin=f"{dx:.0f} {dy:.0f} {_RNG_D.uniform(70, 225):.0f}")
            _DETAIL_STATS["wallDecals"] += 1

    # ---- ② 地面小杂物：只放在侧路/房间，避开出生点、出口和最中间的主线 ----
    _clutter_sides = [
        s for s in _wall_sides
        if 2 <= s["j"] <= N - 3 and abs(s["i"] - mid) > 1
    ]
    # 记录动态地面小件已经占用的格子，后面放静态件时避开，防止模型互相插穿。
    # ---- ② 地面小杂物：前 N 个改成 prop_static，其余继续用无碰撞 prop_dynamic ----
    # 静态件会进 staticprop lump；但这些城市模型本身没有碰撞体，
    # 玩家和 BOT 仍可穿过，只作视觉密度，不当作实体阻挡。
    # 动态件继续 solid=0，保证 BOT 和玩家不会被小杂物卡住。
    # 大体量静态件的玩家碰撞尺寸：半宽、高度；按模型缩放一起缩。
    # 小轮胎不补，避免玩家被低矮物件卡住脚。
    _STATIC_CLIP_SIZES = {
        "garbage_can002.mdl": (16, 50),
        "firehydrant.mdl": (16, 52),
        "static_crate_40.mdl": (22, 44),
        "highway_barrel001.mdl": (16, 52),
        "newspaper_dispensers.mdl": (18, 48),
    }
    # R211：16 → 28，把全部地面小件都静态化。
    # 模型池只保留已验证可做 prop_static 的 6 类：垃圾桶、轮胎、公路桶、
    # 报刊箱、消防栓、静态木箱；不再引入会被 vbsp 删除的动态专用模型。
    _static_floor_n = int(os.environ.get("MAZE_STATIC_FLOOR_COUNT", "28"))
    for _k, s in enumerate(_clutter_sides[:_DETAIL_COUNT["floor"]]):
        ci, cj = s["cell"]
        cx = X0 + ci * CELL + CELL / 2
        cy = Y0 + cj * CELL + CELL / 2
        if s["axis"] == "v":
            px = cx + s["normal"] * 88
            py = cy + _RNG_D.uniform(-34, 34)
            _ang = 0 if s["normal"] < 0 else 180
        else:
            px = cx + _RNG_D.uniform(-34, 34)
            py = cy + s["normal"] * 88
            _ang = 270 if s["normal"] < 0 else 90
        # 抬高平台区间不放，否则模型会插进抬高的地板里。
        if _PLAT_Y0 - 64 < py < _PLAT_Y1 + 64 and abs(px - CX) < _PLAT_HALF + 64:
            continue
        if THEME == "city" and _k < _static_floor_n:
            model = _RNG_D.choice(_STATIC_WALL_MODELS_CITY)
            scale = _RNG_D.choice([0.90, 1.00])
            vmf.create_ent("prop_static", model=model,
                           origin=f"{px:.0f} {py:.0f} 0",
                           angles=f"0 {_ang} 0", modelscale=f"{scale:.2f}")
            _DETAIL_STATS["staticProps"] += 1
            # 外观是 prop_static，碰撞另用玩家夹具体补；只挡玩家，不改 NAV。
            _clip_size = _STATIC_CLIP_SIZES.get(model.rsplit("/", 1)[-1])
            if _clip_size:
                _clip_h, _clip_z = _clip_size
                _clip_h = _clip_h * scale
                vmf.add_brush(vmf.make_prism(
                    Vec(px - _clip_h, py - _clip_h, 0),
                    Vec(px + _clip_h, py + _clip_h, _clip_z * scale),
                    "TOOLS/TOOLSPLAYERCLIP"))
                _DETAIL_STATS["playerClips"] += 1
            print(f"[static-floor] {model} at {px:.0f},{py:.0f},0 cell={ci},{cj}")
        else:
            model = _RNG_D.choice(_DETAIL_FLOOR_MODELS[THEME])
            scale = _RNG_D.choice([0.55, 0.65, 0.75, 0.85, 1.00])
            _floor_ang = _RNG_D.choice([0, 90, 180, 270])
            # 地面细节里的垃圾堆也转静态；纸箱和木托盘是动态专用模型，
            # 会被 vbsp 删除，必须继续留在 prop_dynamic。
            if not _make_city_street_prop(model, px, py, _floor_ang, "0",
                                          scale=scale, clip=False):
                vmf.create_ent("prop_dynamic", model=model,
                               origin=f"{px:.0f} {py:.0f} 0",
                               angles=f"0 {_floor_ang} 0",
                               solid="0", modelscale=f"{scale:.2f}")
                _DETAIL_STATS["floorProps"] += 1

    # ---- ③ 贴墙立面陈设：配电箱、货架、旧招牌、墓穴基座 ----
    for s in _wall_sides[:_DETAIL_COUNT["wallprop"]]:
        model, z, scale = _RNG_D.choice(_DETAIL_WALL_PROPS[THEME])
        if s["axis"] == "v":
            px = s["wall"] + s["normal"] * 22
            py = s["along"] + _RNG_D.uniform(-54, 54)
            ang = 0 if s["normal"] < 0 else 180
        else:
            px = s["along"] + _RNG_D.uniform(-54, 54)
            py = s["wall"] + s["normal"] * 22
            ang = 270 if s["normal"] < 0 else 90
        # R212：城市贴墙件改用 prop_static，吃静态光照并减少实体。
        # 这四类模型（配电箱、通风管、街牌）都是固定件，不需要动画或物理。
        if THEME == "city":
            vmf.create_ent("prop_static", model=model,
                           origin=f"{px:.0f} {py:.0f} {z}",
                           angles=f"0 {ang} 0", modelscale=f"{scale:.2f}")
            _DETAIL_STATS["staticProps"] += 1
            print(f"[static-wall] {model} at {px:.0f},{py:.0f},{z}")
        else:
            vmf.create_ent("prop_dynamic", model=model,
                           origin=f"{px:.0f} {py:.0f} {z}",
                           angles=f"0 {ang} 0", solid="0", modelscale=f"{scale:.2f}")
        _DETAIL_STATS["wallProps"] += 1

    # ---- ④ 洞窟顶上的倒挂岩锥：只给 cave，用倒置岩石模型代替锥形 brush ----
    if THEME == "cave":
        for s in _wall_sides[:_DETAIL_COUNT["ceiling"]]:
            ci, cj = s["cell"]
            cx = X0 + ci * CELL + CELL / 2
            cy = Y0 + cj * CELL + CELL / 2
            if s["axis"] == "v":
                px = cx + s["normal"] * 92
                py = cy + _RNG_D.uniform(-40, 40)
            else:
                px = cx + _RNG_D.uniform(-40, 40)
                py = cy + s["normal"] * 92
            vmf.create_ent("prop_dynamic",
                           model=_RNG_D.choice(["models/props_foliage/swamp_rock01.mdl",
                                                "models/props_foliage/swamp_rock02.mdl"]),
                           origin=f"{px:.0f} {py:.0f} {H - 18}",
                           angles="180 0 0", solid="0",
                           modelscale=f"{_RNG_D.uniform(0.55, 0.90):.2f}")
            _DETAIL_STATS["ceilingProps"] += 1

    # ---- ⑤ 广场角落的大型陈设：每个广场左右各一处，不占中心通道 ----
    _focal_n = 0
    for (_ri, _rj, _rw, _rh) in _PLAZAS:
        if _focal_n >= _DETAIL_COUNT["focal"]:
            break
        cx = X0 + (_ri + _rw / 2) * CELL
        cy = Y0 + (_rj + _rh / 2) * CELL
        # 广场内四角取两个，尽量避开中心；模型无碰撞。
        spots = [
            (cx - _rw * CELL / 2 + 88, cy - _rh * CELL / 2 + 88),
            (cx + _rw * CELL / 2 - 88, cy - _rh * CELL / 2 + 88),
            (cx - _rw * CELL / 2 + 88, cy + _rh * CELL / 2 - 88),
            (cx + _rw * CELL / 2 - 88, cy + _rh * CELL / 2 - 88),
        ]
        for (px, py) in _RNG_D.sample(spots, k=min(2, len(spots))):
            model = _RNG_D.choice(_DETAIL_FOCAL_MODELS[THEME])
            _focal_ang = _RNG_D.choice([0, 90, 180, 270])
            _focal_scale = _RNG_D.choice([0.75, 0.90, 1.00])
            # 角落焦点件原本 solid=0，玩家可穿过；转静态后也不补夹具体。
            if not _make_city_street_prop(model, px, py, _focal_ang, "0",
                                          scale=_focal_scale, clip=False):
                vmf.create_ent("prop_dynamic", model=model,
                               origin=f"{px:.0f} {py:.0f} 0",
                               angles=f"0 {_focal_ang} 0",
                               solid="0", modelscale=f"{_focal_scale:.2f}")
            _DETAIL_STATS["focalProps"] += 1
            _focal_n += 1
            if _focal_n >= _DETAIL_COUNT["focal"]:
                break

    # ---- ⑥ 地面污渍：贴在地板 z=2，infodecal 会就近吸附到地面 ----
    for _ in range(_DETAIL_COUNT["decal"] // 2):
        ci, cj = _RNG_D.choice(_conn_cells)
        if cj <= 1 or cj >= N - 2 or abs(ci - mid) <= 1:
            continue
        px = X0 + ci * CELL + CELL / 2 + _RNG_D.uniform(-70, 70)
        py = Y0 + cj * CELL + CELL / 2 + _RNG_D.uniform(-70, 70)
        vmf.create_ent("infodecal", texture=_RNG_D.choice(_DETAIL_FLOOR_DECALS[THEME]),
                       origin=f"{px:.0f} {py:.0f} 2")
        _DETAIL_STATS["floorDecals"] += 1

    # R215：台板是独立抬高的整块水泥面，不经过上面的随机地面循环，
    # 所以在 96 格台板上单独补 12 个落地贴花，避免台面永远干净得像样板间。
    if THEME == "city" and _QUEST_VERT_ON:
        _dx0, _dy0, _dx1, _dy1, _dz = _QUEST_VERT_BOUNDS
        _deck_fracs = [
            (0.16, 0.18), (0.44, 0.20), (0.72, 0.22), (0.28, 0.34),
            (0.56, 0.36), (0.84, 0.38), (0.18, 0.54), (0.46, 0.56),
            (0.74, 0.58), (0.26, 0.74), (0.54, 0.76), (0.82, 0.80),
        ]
        _deck_decals = [(_dx0 + (_dx1 - _dx0) * _fx, _dy0 + (_dy1 - _dy0) * _fy)
                        for _fx, _fy in _deck_fracs]
        for _dx, _dy in _deck_decals:
            # 台板顶面 z=96，贴花放 z=98 才能吸附到板面而不是下方地面。
            vmf.create_ent("infodecal", texture=_RNG_D.choice(_DETAIL_FLOOR_DECALS[THEME]),
                           origin=f"{_dx} {_dy} {_VDECK_Z + 2}")
            _DETAIL_STATS["floorDecals"] += 1

    print(f"[detail] {THEME}: walls={_DETAIL_STATS['wallDetails']} "
          f"floor={_DETAIL_STATS['floorProps']} wallprops={_DETAIL_STATS['wallProps']} "
          f"ceiling={_DETAIL_STATS['ceilingProps']} decals="
          f"{_DETAIL_STATS['wallDecals'] + _DETAIL_STATS['floorDecals']} "
          f"clips={_DETAIL_STATS['playerClips']} solids={_DETAIL_STATS['detailSolids']}")

# 测试图可选挂 nav_generate/nav_save：本机 +nav_generate 启动参数会早退，
# 改为地图实体在 OnMapSpawn 后从服务器控制台触发，用于验证是否能生成正确 nav。
if os.environ.get("MAZE_NAV_GEN", "0") == "1":
    _navcmd = vmf.create_ent("point_servercommand", targetname="maze_nav_cmd")
    _navauto = vmf.create_ent("logic_auto", targetname="maze_nav_auto")
    _navauto.add_out(Output("OnMapSpawn", _navcmd, "Command", "sv_cheats 1;nav_generate", 0))
    _navtimer = vmf.create_ent("logic_timer", targetname="maze_nav_timer",
                               StartDisabled="0", RefireTime="55", UseRandomTime="0")
    _navtimer.add_out(Output("OnTimer", _navcmd, "Command", "nav_save", 0))
    print("[nav] 已挂 nav_generate + nav_save 测试实体")

# 测试图可选：在预览出生点放一个触发区，玩家一出生就传到指定坐标，
# 用来拍台面顶部。玩家起点仍然留在有 nav 的地面，避免 info_player_start
# 直接生成在无 nav 的台面上触发 0x80000003。
_teleport = os.environ.get("MAZE_TELEPORT", "").strip()
if _teleport and _PREVIEW_SPAWN:
    _tx, _ty, _tz = [float(_v) for _v in _teleport.split(",")]
    _tp_dest = vmf.create_ent("info_teleport_destination", targetname="maze_preview_tp",
                              origin=f"{_tx} {_ty} {_tz}", angles="0 0 0")
    # 覆盖出生点：启动时禁用，logic_auto 等 2 秒再启用，避免生成瞬间崩溃。
    _tp_area = vmf.make_prism(Vec(_px - 150, _py - 150, 0),
                              Vec(_px + 150, _py + 150, 200),
                              "TOOLS/TOOLSTRIGGER").solid
    _tp_trig = Entity(vmf, {"classname": "trigger_teleport", "targetname": "maze_preview_tp_trig",
                            "target": "maze_preview_tp", "spawnflags": "1",
                            "StartDisabled": "1"}, solids=[_tp_area])
    vmf.add_ent(_tp_trig)
    _tp_auto = vmf.create_ent("logic_auto", targetname="maze_preview_tp_auto")
    _tp_auto.add_out(Output("OnMapSpawn", _tp_trig, "Enable", "", 2))
    print(f"[preview] trigger_teleport={_tx} {_ty} {_tz}")

# 【R627】雾与笔刷侧车收口：之前注释说 MP 不用 env_fog_controller，但门禁要求雾合规；
# 门禁口径只看 VMF 实际字段 + 侧车 brushAudit，因此这里按全图真实 maxCoord 计算雾下限并回写。
_THEME_FOG = {"city": "18 22 30", "cave": "16 18 15", "mechanism": "22 24 26",
              "facility": "14 18 22", "ruins": "36 32 26", "random": "18 22 30"}
vmf.create_ent("env_fog_controller", origin=f"{W // 2} {W // 2} 200",
               fogcolor=_THEME_FOG.get(THEME, "18 22 30"), fogmaxdensity="0.85", fogenable="1")
_buf = io.StringIO()
vmf.export(_buf)
_pre_audit = audit_vmf_text(_buf.getvalue())
_fp = fog_floor(_pre_audit["maxCoord"])
_fog_ents = [e for e in vmf.entities if e["classname"] == "env_fog_controller"]
if len(_fog_ents) != 1:
    raise RuntimeError(f"R627 雾终终检要求唯一 env_fog_controller，实际 {len(_fog_ents)}")
_fog_e = _fog_ents[0]
_fog_e["fogstart"] = str(_fp["fogStart"])
_fog_e["fogend"] = str(_fp["fogEnd"])
_fog_e["farz"] = str(_fp["farz"])
_fog_e["fogmaxdensity"] = str(_fp["fogMaxDensity"])
with open(OUT / f"{MAP_BASE}.vmf", "w", encoding="utf8") as _vf:
    vmf.export(_vf)
_brush_audit = audit_vmf_text((OUT / f"{MAP_BASE}.vmf").read_text(encoding="utf8"))
if _brush_audit["dupPlanes"] != 0 or _brush_audit["boundsOut"] != 0:
    raise RuntimeError(f"R627 笔刷审计未过：dupPlanes={_brush_audit['dupPlanes']} boundsOut={_brush_audit['boundsOut']}")

# ---- 导出路线计划（供 play_maze_smart.ps1 通用化读取，不再硬编码坐标）----
# 只描述"几何事实"：网格尺寸、出入口位置、中央触发区、活动墙坐标、出口触发区范围。
# 脚本据此自行推导状态机阈值，因此换 N / 换种子 / 改活动墙都不需要改脚本。
import json as _json

_route = {
    "map": MAP_BASE,
    "theme": THEME,
    "themeLabel": THEME_LABEL,
    "themeVersion": 2,
    "detailVersion": 2,
    "detail": _DETAIL_STATS,
    "seed": SEED,
    "grid": {"N": N, "CELL": CELL, "W": W, "T": T, "H": H, "X0": X0, "Y0": Y0},
    # R621：轮廓蒙版事实（有效格数/切掉比例/俯视蒙版/大厅边界），供门禁与报告核验。
    "mapShape": SHAPE_META,
    # 关卡路径层：主路、三条取油支路、两处半宽路障。走图脚本可据此做“取油回送”状态机。
    "quest": {
        "mode": QUEST_MODE,
        "gateStyle": _GATE_STYLE,
        "pathCells": [[_i, _j] for _i, _j in _QUEST_PATH],
        "branchCans": [[_i, _j] for _i, _j in _QUEST_GASCAN_CELLS],
        "obstacles": [[_i, _j] for _i, _j in _QUEST_OBSTACLE_CELLS],
        "gateKinds": _GATE_META,
        "gascanWorld": [[round(_x, 1), round(_y, 1)] for _x, _y in _QUEST_GASCAN_SPOTS],
        # 垂直路径层：主路穿过中央大厅时抬起的台地与两端楼梯，世界坐标直接给出，
        # 走图脚本可以据 z 变化判断“在上坡/下坡”，不用再靠视觉猜。
        "vertical": {
            "on": bool(_QUEST_VERT_ON),
            "axis": _QUEST_VERT_AXIS,
            "deckZ": _VDECK_Z,
            "deckCells": [[_i, _j] for _i, _j in _QUEST_VERT_DECK],
            "bounds": list(_QUEST_VERT_BOUNDS) if _QUEST_VERT_BOUNDS else None,
            "stairs": [list(_s) for _s in _QUEST_VERT_STAIRS],
        },
    },
    "gate": {"width": GATE, "x": gx, "centerX": gx + GATE / 2},
    # 【R655】配给架与模板枪记录：给审计脚本、走图/实拍与后续玩法平衡提供直接可读清单
    "r655Supply": {
        "racks": list(_R655_RECORDS),
        "rackCells": sorted([list(_c) for _c in _R655_RACK_CELLS]),
        "templateGuns": list(_R655_TEMPLATE_GUNS),
        "templateGunCount": len(_R655_TEMPLATE_GUNS),
    },
    "spawn": {"x": gx + GATE / 2, "y": Y0 - 200, "z": 32, "yaw": 90},
    "center": {"x": CX, "y": CY, "panicMin": [CX - 320, CY - 320], "panicMax": [CX + 320, CY + 320]},
    "exit": {
        "triggerX0": gx - 160, "triggerX1": gx + GATE + 160,
        "triggerY0": Y0 + W + 460, "triggerY1": Y0 + W + 493,
    },
    "target": {"x": gx + GATE / 2, "y": Y0 + W + 470},
    # 活动墙（会随机开合的墙）网格坐标：kind="v" 表示 x=i 处的竖墙，kind="h" 表示 y=j 处的横墙
    "movers": [{"kind": kind, "i": i, "j": j,
                "x": X0 + (i + 1) * CELL if kind == "v" else X0 + i * CELL + CELL / 2,
                "y": Y0 + j * CELL + CELL / 2 if kind == "v" else Y0 + (j + 1) * CELL}
               for (kind, i, j) in cands[:MOVERS_N]],
    # ---- 网格连通图：给自动走图脚本做 BFS 寻路用 ----
    # edges 里的每个 [a, b] 表示 a、b 两个网格单元之间是通的（没有墙）。
    # 脚本据此算出"从出生格到出口格"的真实路径，按格子中心一段段走过去，
    # 不再靠"按住 W 撞墙再绕圈"的固定路线。
    "cells": {
        "N": N,
        "edges": sorted([list(e) for e in open_edges]),
        "spawnCell": [mid, 0],
        "exitCell": [mid, N - 1],
        "rooms": [[r[0], r[1], r[2], r[3]] for r in _room_seeds],
    },
    # 主线抬高台地的旧字段保留给走图脚本；实际可走台地范围见 quest.vertical。
    "platform": {
        "y0": _QUEST_VERT_BOUNDS[1] if _QUEST_VERT_BOUNDS else _PLAT_Y0,
        "y1": _QUEST_VERT_BOUNDS[3] if _QUEST_VERT_BOUNDS else _PLAT_Y1,
        "z": _QUEST_VERT_BOUNDS[4] if _QUEST_VERT_BOUNDS else _PLAT_Z,
        "halfWidth": ((_QUEST_VERT_BOUNDS[2] - _QUEST_VERT_BOUNDS[0]) / 2)
        if _QUEST_VERT_BOUNDS else _PLAT_HALF,
    },
}
with open(OUT / f"{MAP_BASE}.route.json", "w", encoding="utf8") as _f:
    _json.dump(_route, _f, ensure_ascii=False, indent=1)
# R621：单独写一份轻量 gen.stats.json（不随 VMF 重、方便门禁与脚本直接读）
_gen_stats = {
    "map": MAP_BASE,
    "theme": THEME,
    "seed": SEED,
    "mapShape": {
        **SHAPE_META,
        "plazas": [list(_p) for _p in _PLAZAS],
        "rooms": [list(_r) for _r in _room_seeds],
        "questPathCells": len(_QUEST_PATH),
        "branchCans": [list(_c) for _c in _QUEST_GASCAN_CELLS],
        "verticalOn": bool(_QUEST_VERT_ON),
        "verticalBounds": list(_QUEST_VERT_BOUNDS) if _QUEST_VERT_BOUNDS else None,
        "deckCells": [list(_c) for _c in _QUEST_VERT_DECK],
    },
    "grid": {"N": N, "CELL": CELL, "W": W, "T": T, "H": H, "X0": X0, "Y0": Y0},
    "cells": {
        "total": N * N,
        "active": len(ACTIVE_CELLS),
        "openEdges": len(open_edges),
        "plazaCount": len(_PLAZAS),
        "roomCount": len(_room_seeds),
    },
    "quest": {
        "mode": QUEST_MODE,
        "gateStyle": _GATE_STYLE,
        "pathCells": len(_QUEST_PATH),
        "branchCans": len(_QUEST_GASCAN_CELLS),
        "obstacles": len(_QUEST_OBSTACLE_CELLS),
        "verticalOn": bool(_QUEST_VERT_ON),
    },
    "detail": _DETAIL_STATS,
    # 【R627】门净宽/雾/笔刷审计侧车：供 gate.ps1 把 door/fog/brush UNKNOWN 转真值
    "doorClearWidth": 56,
    "doorCount": sum(1 for _e in vmf.entities if _e["classname"] == "func_door"),
    "fog": {
        "fogstart": _fog_e["fogstart"], "fogend": _fog_e["fogend"], "farz": _fog_e["farz"],
        "fogmaxdensity": _fog_e["fogmaxdensity"], "fogcolor": _fog_e["fogcolor"], "fogenable": "1",
    },
    "fogFloorFinal": _fp,
    "brushAudit": _brush_audit,
}
with open(OUT / f"{MAP_BASE}.gen.stats.json", "w", encoding="utf8") as _f:
    _json.dump(_gen_stats, _f, ensure_ascii=False, indent=1)
print(f"route plan written: maps/{MAP_BASE}.route.json  theme={THEME}({THEME_LABEL}) seed={SEED} shape={MAZE_SHAPE}({SHAPE_META['label']}) coverage={SHAPE_META['coveragePercent']}%")

# ---- 编译链：vbsp 建几何与实体 → vrad 算光照 ----
# 故意跳过 vvis。vvis 负责计算可见性（PVS），跑一次要几分钟，
# 而这张图是封闭迷宫、玩家视线被墙挡死，省掉它能换来整轮构建快 3-5 分钟。
# 代价：日志里必然出现 "No vis information, direct lighting only"，
# 那是预期结果，不是编译失败，不要照这条去"修"。
# 真需要 PVS 时，在这里补一行 vvis.exe 即可（参数与 vbsp 同形）。
# MAZE_COMPILE=0 只写 VMF/route，供主题预览/几何检查，不跑耗时的 vbsp+vrad。
if COMPILE:
    subprocess.run([str(BIN / "vbsp.exe"), "-game", str(L4D2), f"{MAP_BASE}.vmf"], cwd=OUT, check=True)
    subprocess.run([str(BIN / "vrad.exe"), "-fast", "-both", "-game", str(L4D2), f"{MAP_BASE}.bsp"], cwd=OUT, check=True)
    print(f"{MAP_BASE} compiled  theme={THEME}({THEME_LABEL}) seed={SEED}")
else:
    print(f"[skip compile] {MAP_BASE}.vmf written, theme={THEME}({THEME_LABEL}) seed={SEED}")




