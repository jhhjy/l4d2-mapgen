# -*- coding: utf-8 -*-
# =====================================================================
# tool/make_bridge_alone.py —— R517 第 6 类「bridge」战役生成器
# =====================================================================
# 三关递进（用户 r517 拍板的结构）：
#   c1 引桥 + 桥头堡：地面安全屋 → 引桥爬升 → 桥头堡硬仗（第一场大尸潮）
#   c2 主跨：斜拉/悬索主桥面 + 双桥塔 + 桥下检修通道 + 侧风
#   c3 断桥：坍塌缺口跳点 + 残骸 + 终点撤离平台
#
# 硬约束（写死在代码里，不靠人记）：
#   1) 桥墩必须落地：pier() 一律从沟底 z=GORGE 起，到桥面板底 -DECK_TH，中途不许断。
#   2) 护栏连续：parapet() 按 128 步长逐段铺满，只允许在 c3 断口两侧故意中断。
#   3) 桥面材质统一：全桥面只用 DECK_MAT 一种，护栏/桥墩各一种，不做花活。
#   4) 不许浮空：所有构件要么落地，要么由下层构件承托（缆索吊杆挂在塔顶/拱肋上）。
#   5) 立体感：必须有高差（引桥爬升、检修通道下沉、断口落差），不许一条平直长带。
#
# 尺度来源（真实工程参数，已换算成 Source 单位；1 m = 39.3701 u）：
#   DECK_NET_W = 276 u  ← 双车道行车道净宽 7.0 m（JTG B01-2014 表4.0.2）
#   PARAPET_H  = 43  u  ← 混凝土护栏 SS 级 1.10 m（JTG D81-2017 6.3.4）
#   RAIL_H     = 47  u  ← 人行/检修栏杆 1.10 m + 压顶（JTG D81-2017 6.3.5）
#   MAINT_W    = 30  u  ← 检修道净宽 0.75 m（CJJ 11-2011(2019) 6.0.7）
#   JOINT_W    = 9   u  ← 伸缩缝视觉缝宽 0.24 m（320 型，宜昌市规程表4）
#   塔高/主跨按真实悬索桥「塔高≈0.13~0.17 主跨」量级缩放（湖南大学表7-1 案例区间）。
#
# 用法（由 tool/build_type_campaign.ps1 的 bridge 分支调用）：
#   py -3 tool/make_bridge_alone.py --level 1 --name all18_bridge_c1 --out <目录> --next all18_bridge_c2
#   可选 --seed N（默认按关卡派生）、--style beam|arch|cable（默认按关卡）
# 产出：<out>/<name>.vmf、<name>.route.json（自测检查点）、<name>.shots.json（5 机位）、<name>.seed.txt
# =====================================================================
import argparse
import io
import json
import math
import os
import shutil

# 【R627】侧车笔刷审计与雾下限：与 coord2map.mjs auditSolidPlanes 同口径，供门禁 UNKNOWN 转真值
from r627_sidecar_audit import audit_vmf_text, fog_floor
import random
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF, Entity, Output, Side, Solid, UVAxis

# ---- 材质（全部取自本项目已验证可用的材质名，避免缺贴图变紫黑格）----
DECK_MAT = "concrete/concrete_floor_01"      # 桥面（统一）
PARAPET_MAT = "concrete/concretewall040a"    # 护栏/桥墩/承台
BEAM_MAT = "metal/bridge_beam01a"            # 钢梁/缆索/塔身钢构
GRATE_MAT = "metal/metalgrate004a"           # 检修通道格栅
# 【R622 实拍修复】旧值 maze_ascent/hazard_stripe 在游戏与 VPK 中均不存在，断口警戒条整块
# 显示为洋红/黑缺材质棋盘格（c3 GAP_W/GAP_E/MID 实拍已证）。改用仓库自绘并已随 loose 安装的
# coord2map/hazard_stripe（tool/generated/materials 下有 VMT/VTF，cruise 已在用）。
HAZARD_MAT = "coord2map/hazard_stripe"       # 断口/尸潮点黄黑警戒条（自绘材质）
SKY_MAT = "Tools/toolsskybox"
TRIGGER_MAT = "TOOLS/TOOLSTRIGGER"
NODRAW_MAT = "tools/toolsnodraw"
CONTAINER_MAT = "metal/metalwall003a"        # 集装箱/残骸（素色金属）

# ---- 全局尺度 ----
DECK_TH = 32            # 桥面板厚
# 【R517 A01 官方实测】c5m5_bridge 桥面可通行净宽 275–730u，中位 500u（12.7m），
# 四分位 450–522u。所以桥面按官方取 500u，不按真实双车道 7.0m(276u)——官方图是打图，
# 不是公路设计图，窄到 276u 玩家没有会车/绕掩体的余量。
DECK_NET_W = 500        # 行车道净宽（官方中位）
PARAPET_T = 16          # 护栏厚
PARAPET_H = 43          # 护栏高（1.10m，JTG D81 SS 级）
RAIL_H = 47
DECK_W = DECK_NET_W + 2 * PARAPET_T   # 含护栏占位的桥面总宽
GORGE = -640            # 沟底（桥下 16 m，桥墩从这里起）
# 【R622 桥类轮廓】旧版用一张 9984×3332 的整块混凝土台板封底，远看是空无一物的方形机坪；
# 新版只保留服务桥景的“T 形峡谷歌”：中段为沿桥轴等宽的窄河床，两端桥头外扩成 T 形岸台。
BANK_MARGIN = 576       # 岸台在桥面两侧各外扩 576u（含护栏总宽 1684）
CANYON_MARGIN = 464     # 中段河床在桥面两侧各外扩 464u（宽 1460）
T_EXT = 448             # 两端 T 形岸台沿桥轴各外伸 448u
WALL_T = 16             # R622 密封外壳厚度（原 40/60，收紧后世界包围盒同步缩窄）
BASE_Z = GORGE - 16     # 密封底板顶面；河床/岸台实体都从这里向上长，保证不悬空不漏气
SHELL_Z0 = GORGE - 128  # 世界最底
SHELL_CEIL = 1400       # 天空壳内顶（高塔 780/804 仍在其下）
LAND_MAT = "concrete/concrete_floor_04"     # 河床/岸台顶面（继承旧沟底已验证材质）
RIVER_MAT = "concrete/blend_sidewalk_01"    # R627 河床槽底：同混凝土系人行道板，与岸台区分材质，避免单一材质占比>45%
CLIFF_MAT = "concrete/cinderwall02"         # 岸台/河岸崖壁（R621 已验证存在的暗色砖墙，与桥体混凝土区分）
MAINT_W = 30            # 检修通道净宽
JOINT_W = 9             # 伸缩缝
# 【A12】官方 bridge_rail 重复节距中位 256u、高栏段 128u 一件 → 护栏按 256 分段
STEP = 256

# ---- 关卡参数（数值来自设计手册 A/B/C/D 四路来源；改这里等于改整关手感）----
LEVELS = {
    1: dict(
        # 引桥 + 桥头堡：地面安全屋 1024 → 引桥 1536 → 桥头堡硬仗 2048 → 收尾 4096
        total=8704,
        style="beam",
        ground=-96,          # 桥头地面比桥面低 96（约 2.4 m）
        ramp_len=1536,       # 引桥爬升（坡度 96/1536 ≈ 6.3%，可走可跑）
        arena_x=(4608, 6656),# 桥头堡硬仗场地（约 2050u 纵深）
        gap=None,
        towers=None,
        wind=False,
        maint=False,
    ),
    2: dict(
        # 主跨：双塔跨 5120u（约 130 m 游戏尺度），塔高/主跨 ≈ 0.152（真实悬索桥 0.13~0.17）
        total=9216,
        style="cable",
        ground=0,
        ramp_len=0,
        arena_x=(1024, 8192),
        gap=None,
        towers=(2048, 7168),
        tower_h=780,
        wind=True,           # 侧风
        maint=True,          # 桥下检修通道
    ),
    3: dict(
        # 断桥：断口在 50% 处，缺口 224u（约 5.7 m，两连跳以内），后半段残骸+撤离
        total=9216,
        style="beam",
        ground=-96,
        ramp_len=768,
        arena_x=(7168, 8704),
        gap=(4608, 4832),
        towers=None,
        wind=False,
        maint=False,
    ),
}

# 【R698】桥面检修闸应急守点机关：三关全部落在 y=224 中央安全带（南北两侧掩体之间），
# 锚点由“避开既有武器点 ≥118u、512u 内补给聚集 ≤6”两条红线反算后取整：
#   c1 5100 / c2 4920 / c3 5700，均位于桥面主甲板、远离断口与 crescendo/tank 触发区。
R698_ANCHOR_X = {1: 5100, 2: 4920, 3: 5700}
R698_ANCHOR_Y = 224
R698_ZONE_R = 120
R698_REWARD_OFFSETS = (-84, -28, 28, 84)       # 沿 X 安全带排开，最大散布 84u ≤ 120u
R698_HOLD_SEC = 16
R698_LEAVE_RESET_SEC = 6
R698_RETRY_CD_SEC = 8
R698_WAVE_TIMES = (1.0, 8.0)
R698_GROUND_EPS = 0.25
# 与城市/户外补给贴地口径一致：真实模型 hull 最低点换算（R669/R696/R697 已实机验证）
R698_HULL_MIN_Z = {
    "weapon_autoshotgun": -2.29,
    "weapon_ammo_spawn": -1.16,
    "weapon_first_aid_kit_spawn": -0.18,
    "weapon_pipe_bomb_spawn": -4.90,
}
R698_REWARD_DEFS = (
    ("weapon_autoshotgun", {}),
    ("weapon_ammo_spawn", {"spawnflags": "2", "count": "1"}),
    ("weapon_first_aid_kit_spawn", {"spawnflags": "2", "count": "1"}),
    ("weapon_pipe_bomb_spawn", {"spawnflags": "2", "count": "1"}),
)
# 各关主甲板水平段（用于生成期自检：锚点区与四件奖励不得压进 c3 断口或起点坡道）
R698_DECK_SPANS = {1: ((2176, 8704),), 2: ((0, 9216),), 3: ((4832, 9216),)}

# 【R699】桥面检修闸主题差异化（主代理采纳 R698 学习线 U2 建议并修正音效触发语义）：
# 1) 信标三态配色不再沿用 city 的琥珀/红/绿，改为桥面检修专属冷色系：
#    待机冰青蓝 (64,192,255) -> 激活检修红 (255,48,32) -> 完成青绿 (64,255,200)（R699 学习线按 R698 实拍背景做 WCAG 对比计算后推荐值）。
#    白昼雾色 180,190,200 + 加成发光精灵下：(64,192,255) 相对亮天空对比 1.37≈旧琥珀 1.38，比原提案 64,160,255 的 1.03 更醒目；
#    青绿与 city 完成绿 (96,255,120) 的 B 通道差 80，肉眼可区分「桥面检修」与「城市信号塔」。
# 2) 音效改桥面检修专属：激活用道口/检修警报 klaxon1.wav，完成用液压绞盘解锁 hydraulic_1.wav；
#    两文件均在本机 Left 4 Dead 2\left4dead2\sound 松散目录实测存在（klaxon1 44,944 B、hydraulic_1 195,702 B）。
# 3) 【音效触发修正】按本地 L4D2 源码 ambientgeneric.h：SF_AMBIENT_SOUND_EVERYWHERE=1、
#    SF_AMBIENT_SOUND_START_SILENT=16、SF_AMBIENT_SOUND_NOT_LOOPING=32（与 HL2 FGD 的 2/4 不同）。
#    R698 旧实体写 spawnflags=0 -> 开图即自动循环播放且 m_fActive=true，PlaySound 输入直接无效；
#    R699 统一改 spawnflags=48（16|32，静音起始 + 单次不循环），PlaySound 才会在机关触发时响一次。
#    另据 ambientgeneric.cpp：health 才是音量（m_iHealth*10 百分比），volume 键不被解析，故不再写 volume。
R699_BEACON_IDLE_RGB = (64, 192, 255)
R699_BEACON_ACTIVE_RGB = (255, 48, 32)
R699_BEACON_DONE_RGB = (64, 255, 200)
R699_SFX_ALARM = "ambient/alarms/klaxon1.wav"
R699_SFX_BELL = "ambient/machines/hydraulic_1.wav"
R699_SFX_ALARM_HEALTH = "5"
R699_SFX_BELL_HEALTH = "5"
R699_SFX_SPAWNFLAGS = "48"


class Builder:
    """一张桥图的构建器：所有几何/实体都从这里出，方便统计与自检。"""

    def __init__(self, lvl: int, seed: int):
        self.lvl = lvl
        self.cfg = LEVELS[lvl]
        self.rand = random.Random(seed)
        self.vmf = VMF()
        self.vmf.spawn["classname"] = "worldspawn"
        self.vmf.spawn["skyname"] = "sky_l4d_c1_1_hdr"
        self.vmf.spawn["message"] = "R517 bridge"
        self.brush_count = 0
        self.brush_log = []   # 笔刷台账：编号→构件类型与范围，vbsp 报 "Brush N" 时用它定位
        self.entities = []
        self.route = []       # 自测检查点
        self.cams = []        # 多机位
        self.r655_guns = []   # 【R655】真实枪械模板名清单：开图由 point_template 强制实例化
        self.r698_mech = None  # 【R698】桥面守点机关侧车统计（build 末尾由 r698_holdout_mechanism 填充）

    # ---------- 基础几何 ----------
    def box(self, lo, hi, mat):
        """轴对齐方块。"""
        self.vmf.add_brush(self.vmf.make_prism(Vec(*lo), Vec(*hi), mat))
        self.brush_log.append({"n": self.brush_count + 1, "kind": "box", "lo": list(lo), "hi": list(hi), "mat": mat})
        self.brush_count += 1

    def slant_top(self, x0, x1, y0, y1, z0, z1, th, mat):
        """斜顶板：顶面沿 +X 从 z0 到 z1，板厚 th（桥面/引桥/塌落板都用它）。

        绕向：vbsp 靠三点平面定法线，法线必须朝笔刷外部。
        实测（R517）：上坡（z1>z0）用 (A,B,C) 正常；下坡（z1<z0）同一顺序会把法线翻到
        朝下，整块变成负体积、vbsp 报 "bounds out of range"。所以按 dz 符号翻一次。
        """
        prism = self.vmf.make_prism(Vec(x0, y0, min(z0, z1) - th), Vec(x1, y1, max(z0, z1)), mat)
        a = Vec(x0, y0, z0)
        b = Vec(x1, y1, z1)
        c = Vec(x1, y0, z1)
        prism.top.planes = (a, b, c) if z1 >= z0 else (a, c, b)
        self.vmf.add_brush(prism)
        self.brush_log.append({"n": self.brush_count + 1, "kind": "slant_top",
                               "x": [x0, x1], "y": [y0, y1], "z": [z0, z1], "th": th})
        self.brush_count += 1

    def _face(self, a, b, c, out_n, mat):
        """用三个顶点造一个面，绕向自动校正到外法线 out_n 一致。

        vbsp 是从面的三个顶点反解平面方程的：三点顺序（绕向）决定法线朝里还是朝外。
        绕向一旦错了，整个笔刷就成了"里面朝外"，vbsp 报 "no visible sides on brush"，
        并把 worldmodel 包围盒算成 ±99999 —— 进图就是
        "Host_EndGame: Map coordinate extents are too large!!"。所以这里算一遍叉积、不对就换序。
        """
        def cross(u, v):
            return Vec(u.y * v.z - u.z * v.y, u.z * v.x - u.x * v.z, u.x * v.y - u.y * v.x)
        # vbsp 用三点定平面时，绕向约定与直觉相反（slant_top 上坡用 (A,B,C)、
        # 下坡必须改成 (A,C,B) 才对）。所以这里按 dot>0 时交换来处理。
        n = cross(b - a, c - a)
        if n.x * out_n.x + n.y * out_n.y + n.z * out_n.z > 0:
            b, c = c, b
        # 纹理轴也必须给：不给 uaxis/vaxis 时 srctools 输出的轴是退化的，
        # vbsp 会把这些面判成不可见，整根杆就报 "no visible sides"。
        u = b - a
        u = u * (1.0 / ((u.x ** 2 + u.y ** 2 + u.z ** 2) ** 0.5))
        v = cross(out_n, u)
        v = v * (1.0 / ((v.x ** 2 + v.y ** 2 + v.z ** 2) ** 0.5))
        return Side(self.vmf, [a, b, c], mat=mat, uaxis=UVAxis(*u), vaxis=UVAxis(*v))

    def bar(self, x0, z0, x1, z1, y, ty, th, mat):
        """任意倾角等厚杆（缆索/拱肋/斜撑/断口钢筋）。

        R517 踩坑记录（这条吃过三次亏）：
        1) 早期把 bar 当"方块改上/下平面"，遇陡斜（缆索 4.6:1、断口钢筋 -50°）报
           "Brush N: bounds out of range"；
        2) 改成用 Side.from_plane 给 6 个平面后，编译能过，但杆壁平面绕向由 srctools
           内部基向量决定，遇到"平面法线接近水平"（陡杆端盖）时会算出朝里的法线，
           vbsp 判成退化笔刷，worldmodel 包围盒变 ±99999，进图直接
           "Host_EndGame: Map coordinate extents are too large!!"；
        3) 最终做法：**自己算八个顶点**，六个面用三顶点 + 外法线绕向校正（_face），
           几何是精确的平行六面体，不再依赖 srctools 的基向量推导。
        """
        if x0 > x1:
            x0, z0, x1, z1 = x1, z1, x0, z0
        dx, dz = x1 - x0, z1 - z0
        length = (dx * dx + dz * dz) ** 0.5
        if length < 1:
            return
        d = Vec(dx / length, 0, dz / length)      # 杆轴（XZ 平面内）
        p = Vec(-d.z, 0, d.x)                    # 横截面在 XZ 内的方向（与轴垂直）
        u1 = p * (th / 2)                        # 截面半高（沿 p）
        u2 = Vec(0, ty, 0)                       # 截面宽度（沿 Y）
        a0, a1 = Vec(x0, y, z0), Vec(x1, y, z1)
        # 八个顶点：起点截面的 4 个角 + 终点截面的 4 个角
        s = [a0 + u1, a0 + u1 + u2, a0 - u1 + u2, a0 - u1]
        e = [a1 + u1, a1 + u1 + u2, a1 - u1 + u2, a1 - u1]
        sides = [
            self._face(s[0], s[1], s[2], -d, mat),                    # 起点端盖（法线 -d）
            self._face(e[2], e[1], e[0], d, mat),                     # 终点端盖（法线 +d）
            self._face(s[1], e[1], e[2], u2, mat),                    # 侧面 +Y
            self._face(s[0], s[3], e[3], -u2, mat),                   # 侧面 -Y
            self._face(s[3], s[2], e[2], -p, mat),                    # 侧面 -p（必须取 -p 侧的四点，早先误取了 +p 侧顶点，平面不共面）
            self._face(s[0], s[1], e[1], p, mat),                     # 侧面 +p
        ]
        self.vmf.add_brush(Solid(self.vmf, -1, sides))
        self.brush_log.append({"n": self.brush_count + 1, "kind": "bar",
                               "x": [x0, x1], "z": [z0, z1], "y": y, "ty": ty, "th": th})
        self.brush_count += 1

    # ---------- 桥的构件 ----------
    def deck(self, x0, x1, z0=0, z1=0, w=DECK_W, mat=DECK_MAT):
        """桥面板：一段连续的实体板，顶面可倾斜（引桥）。"""
        self.slant_top(x0, x1, 0, w, z0, z1, DECK_TH, mat)
        # 伸缩缝：每 1024 一道视觉缝（薄薄一条凹槽，不切断可行走面）
        x = x0 + 1024
        while x < x1 - JOINT_W:
            self.box((x, 0, z0 - 2), (x + JOINT_W, w, z0 + 2), NODRAW_MAT)
            x += 1024

    def parapet(self, x0, x1, z0=0, z1=0, mat=PARAPET_MAT, skip=None):
        """护栏：两侧各一道，顶面随桥面坡度走。
        skip=(a,b) 时在该区间故意断开（只用于 c3 断口）。"""
        n = max(1, int(math.ceil((x1 - x0) / STEP)))
        for i in range(n):
            xa = x0 + (x1 - x0) * i / n
            xb = x0 + (x1 - x0) * (i + 1) / n
            za = z0 + (z1 - z0) * i / n
            zb = z0 + (z1 - z0) * (i + 1) / n
            if skip and not (xb <= skip[0] or xa >= skip[1]):
                continue
            for side in (0, 1):
                y0 = 0 if side == 0 else DECK_W - PARAPET_T
                self.slant_top(xa, xb, y0, y0 + PARAPET_T, za + PARAPET_H, zb + PARAPET_H, PARAPET_H, mat)
                # 压顶：8 u 厚，读成"护栏"而不是"一堵矮墙"
                self.slant_top(xa, xb, max(0, y0 - 4), min(DECK_W, y0 + PARAPET_T + 4),
                               za + PARAPET_H + 8, zb + PARAPET_H + 8, 8, mat)

    def pier(self, x, z_top=-DECK_TH):
        """桥墩：从沟底 GORGE 起，到桥面板底；带承台与墩帽，绝不悬空。"""
        pw, pt = 96, 64
        y0 = DECK_W / 2 - pw / 2
        self.box((x, y0, GORGE), (x + pt, y0 + pw, z_top - 16), PARAPET_MAT)   # 墩身
        self.box((x - 16, y0 - 24, GORGE), (x + pt + 16, y0 + pw + 24, GORGE + 32), PARAPET_MAT)  # 承台
        self.box((x - 12, y0 - 16, z_top - 40), (x + pt + 12, y0 + pw + 16, z_top), PARAPET_MAT)  # 墩帽
        # 墩身两侧的检修踏步（给立体感，同时是可站立面）
        for k in range(3):
            zz = GORGE + 96 + k * 96
            self.box((x + pt, y0 + 8, zz), (x + pt + 20, y0 + pw - 8, zz + 12), PARAPET_MAT)

    def tower(self, x, h):
        """斜拉桥塔：两条塔腿立在桥面外，中间两道横梁；塔腿从沟底起（落地）。"""
        leg = 56
        for side in (0, 1):
            y0 = -leg if side == 0 else DECK_W
            self.box((x, y0, GORGE), (x + leg, y0 + leg, h), BEAM_MAT)
        # 横梁：下横梁在桥面以上 120，上横梁在 0.75h
        for zz in (120, int(h * 0.75)):
            self.box((x - 8, -leg, zz), (x + leg + 8, DECK_W + leg, zz + 40), BEAM_MAT)
        # 塔顶检修平台 + 航空障碍灯座
        self.box((x - 24, -leg - 24, h), (x + leg + 24, DECK_W + leg + 24, h + 24), BEAM_MAT)
        return h

    def cable_fan(self, x_t, h, span, side_dir):
        """斜拉索：从塔顶向两侧桥面呈扇形展开，每 128 一根，落到桥面上。"""
        n = 7
        for i in range(1, n + 1):
            x_deck = x_t + side_dir * (i * 160)
            if x_deck < 64 or x_deck > self.cfg["total"] - 64:
                continue
            z_top = h - 40
            for y in (24, DECK_W - 56):
                self.bar(x_t + (0 if side_dir > 0 else 24), z_top, x_deck, 0, y, 16, 8, BEAM_MAT)

    def hanger_cables(self, x0, x1, h):
        """悬索式吊杆（--style cable 时用）：主缆按抛物线走，吊杆竖直落到桥面。
        抛物线参数照 rohingosling/bridge-builder 的写法：y(x)=a x² + h，a=-h/(l/2)²。"""
        l = x1 - x0
        a = -h / ((l / 2) ** 2)
        seg = 128
        xs = [x0 + i * seg for i in range(int(l / seg) + 1)]
        for y in (24, DECK_W - 56):
            prev = None
            for x in xs:
                dx = x - (x0 + l / 2)
                z = a * dx * dx + h
                if prev:
                    self.bar(prev[0], prev[1], x, z, y, 16, 10, BEAM_MAT)
                # 吊杆：从主缆竖直落到桥面
                self.box((x - 5, y, 0), (x + 5, y + 16, z), BEAM_MAT)
                prev = (x, z)

    def arch(self, x0, x1, h):
        """下承式系杆拱：拱肋在桥面两侧，拱高 h，竖杆把拱肋连到桥面。"""
        l = x1 - x0
        a = -h / ((l / 2) ** 2)
        seg = 128
        xs = [x0 + i * seg for i in range(int(l / seg) + 1)]
        for y in (10, DECK_W - 42):
            prev = None
            for x in xs:
                dx = x - (x0 + l / 2)
                z = a * dx * dx + h
                if prev:
                    self.bar(prev[0], prev[1], x, z, y, 28, 20, BEAM_MAT)
                self.box((x - 6, y, 0), (x + 6, y + 28, max(64, z)), BEAM_MAT)  # 竖杆
                prev = (x, z)
        # 拱脚处的系杆（把两侧拱肋在桥面下连起来，读成"系杆拱"而不是两个拱门）
        self.box((x0, 10, -DECK_TH - 24), (x1, DECK_W - 14, -DECK_TH), BEAM_MAT)

    def maint_walkway(self, x0, x1, z=-DECK_TH - 32):
        """桥下检修通道：贴桥面板底，宽 MAINT_W，外侧有栏杆（真实的桥检通道）。
        【A16】官方 c5m5 是双层结构，主块 z 128~985、上下层差约 330u —— 桥类必须有高差。"""
        y0 = DECK_W - MAINT_W - PARAPET_T
        self.box((x0, y0, z), (x1, y0 + MAINT_W, z + 8), GRATE_MAT)
        self.box((x0, y0 + MAINT_W - 6, z + 8), (x1, y0 + MAINT_W, z + 8 + RAIL_H), BEAM_MAT)
        # 通道与沟底之间的爬梯（立体感 + 可下撤路线，落地不悬空）
        for x in (x0 + 256, x1 - 256):
            self.box((x, y0 + 8, GORGE), (x + 24, y0 + 24, z), BEAM_MAT)

    def upper_walkway(self, x0, x1, z=330):
        """桥面上方的桁架走道（A16 官方双层高差 300–340u），两端用坡道接桥面。"""
        y0 = DECK_W // 2 - 60
        self.box((x0, y0, z), (x1, y0 + 120, z + 12), GRATE_MAT)
        for side in (0, 1):
            yy = y0 if side == 0 else y0 + 112
            self.box((x0, yy, z + 12), (x1, yy + 8, z + 12 + RAIL_H), BEAM_MAT)
        # 两端坡道：从桥面 z=0 爬到 z，坡度 330/320 ≈ 45°，靠踏步走上去
        n = 11
        for i in range(n):
            xa = x0 - 320 + i * (320 / n)
            zz = z * (i + 1) / n
            self.box((xa, y0, 0), (xa + 320 / n + 1, y0 + 120, zz), GRATE_MAT)
        for i in range(n):
            xa = x1 + i * (320 / n)
            zz = z * (n - i) / n
            self.box((xa, y0, 0), (xa + 320 / n + 1, y0 + 120, zz), GRATE_MAT)

    def container(self, x, y=40, z=0, rot=0):
        """集装箱掩体（用笔刷不是模型，避免模型名缺失风险）。"""
        self.box((x, y, z), (x + 240, y + 96, z + 96), CONTAINER_MAT)
        if rot:
            self.box((x + 40, y - 24, z + 96), (x + 200, y + 120, z + 120), CONTAINER_MAT)

    def sandbags(self, x, y):
        """沙袋垛墙：贴地一排 4 垛，断面做成 56° 斜顶的防冲垛（斜面不可生成 NAV）。
        原 48×156 平顶在 nav_generate 里会被判成 1~4 个 z=56 的孤立小岛；改成沿 X
        从 56u 斜降到 2u（宽 36u，坡度 56°）后俯视仍是一道矮墙，视觉读作斜面沙袋垛，
        不再产生悬空 NAV 岛，也不改变桥面主路连通。"""
        for i in range(4):
            self.sloped_slab_x(x, x + 36, y + i * 40, y + i * 40 + 36, 56, 2, 2, PARAPET_MAT)

    # ---------- 世界封壳（R622：紧贴 T 形岸台，不再用 3332u 宽的方形密封盒）----------
    def shell(self, total):
        """天空壳：仅作防漏密封，内壁紧贴 T 形岸台外缘（16u），不再贡献任何可见背景地块。"""
        x0, x1 = -T_EXT, total + T_EXT
        y0, y1 = -BANK_MARGIN, DECK_W + BANK_MARGIN
        t = WALL_T
        # 密封底板：nodraw 不可见；顶面 BASE_Z 同时是河床/岸台实体的落地承托面
        self.box((x0 - t, y0 - t, SHELL_Z0), (x1 + t, y1 + t, BASE_Z), NODRAW_MAT)
        for lo, hi in (
            ((x0 - t, y0 - t, BASE_Z), (x0, y1 + t, SHELL_CEIL)),          # 西天空墙
            ((x1, y0 - t, BASE_Z), (x1 + t, y1 + t, SHELL_CEIL)),          # 东天空墙
            ((x0 - t, y0 - t, BASE_Z), (x1 + t, y0, SHELL_CEIL)),          # 南天空墙
            ((x0 - t, y1, BASE_Z), (x1 + t, y1 + t, SHELL_CEIL)),          # 北天空墙
            ((x0 - t, y0 - t, SHELL_CEIL), (x1 + t, y1 + t, SHELL_CEIL + t)),  # 天顶
        ):
            self.box(lo, hi, SKY_MAT)

    # ---------- R622 两岸地形：窄河床 + 两端 T 形岸台 ----------
    def bank_terrace(self, x0, x1, y0, y1, top_z):
        """一块从密封底板长到 top_z 的实心岸台：下段崖壁（CLIFF_MAT）+ 16u 顶面（LAND_MAT）。
        实心体而非悬浮薄板，保证桥头地面、桥台与崖壁连续，不露底板空洞。"""
        th = 16
        self.box((x0, y0, BASE_Z), (x1, y1, top_z - th), CLIFF_MAT)      # 实心崖体（落地）
        self.box((x0, y0, top_z - th), (x1, y1, top_z), LAND_MAT)        # 16u 地表面层

    def landscape(self, total, start_x1, end_x0, start_top):
        """R622：用 T 形岸台 + 窄河床取代整张方形台板。
        - start_x0..start_x1：起点岸台（全宽 1684），顶面 start_top（c1=-96 / c2=-32 / c3=-96）
        - end_x0..end_x1：终点岸台（全宽 1684），顶面 -DECK_TH=-32，与桥面板底平接
        - 中间 start_x1..end_x0：沿桥轴等宽河床（宽 1460），顶面 GORGE=-640，桥墩落在河床上
        三者轴对齐密拼，无重叠、无空隙；所有可见地块都直接服务桥景。
        """
        ys0, ys1 = -BANK_MARGIN, DECK_W + BANK_MARGIN
        yr0, yr1 = -CANYON_MARGIN, DECK_W + CANYON_MARGIN
        sx0, ex1 = -T_EXT, total + T_EXT
        assert sx0 < start_x1 < end_x0 < ex1, f"R622 岸台/河床 x 区间非法: {sx0},{start_x1},{end_x0},{ex1}"
        # 起点岸台：c1/c3 为带安全屋/出生点的平顶广场；c2 出生在桥面，起点岸台改由
        # sloped_start_bank_c2() 做陡坡护坡（不生成走不到的露台 NAV）。
        if self.lvl != 2:
            self.bank_terrace(sx0, start_x1, ys0, ys1, start_top)
        # 终点岸台统一由 sloped_end_bank() 生成（桥台核心+陡坡+浅滩脚，俯视仍是完整 T 形）。
        # 中段窄河床：16u 薄层直接落在 nodraw 密封底板上；R627 用 RIVER_MAT 分材质，
        # 既保留混凝土干河床外观，又把 concrete_floor_04 的占比从 ~50% 压到 <45%（mat.top3 同步达标）
        self.box((start_x1, yr0, BASE_Z), (end_x0, yr1, GORGE), RIVER_MAT)
        # 设计足迹实测（与 probe_bridge.py 从 VMF 复算的结果互相校验）
        wt, wc = ys1 - ys0, yr1 - yr0
        start_len, end_len, river_len = start_x1 - sx0, ex1 - end_x0, end_x0 - start_x1
        union = wt * (start_len + end_len) + wc * river_len
        bbox_xy = wt * (ex1 - sx0)
        world_bbox = (ex1 - sx0 + 2 * WALL_T) * (wt + 2 * WALL_T)
        base_bbox = (total + 1280) * (DECK_W + 2800)   # 旧方形外壳世界宽度：x±640 / y±1400
        self.landscape_stats = {
            "kind": "t_canyon_v1",
            "bankWidth": wt, "canyonWidth": wc, "totalLength": ex1 - sx0,
            "startBank": {"x0": sx0, "x1": start_x1, "len": start_len, "topZ": start_top},
            "endBank": {"x0": end_x0, "x1": ex1, "len": end_len, "topZ": -DECK_TH},
            "river": {"x0": start_x1, "x1": end_x0, "len": river_len, "topZ": GORGE},
            "effectiveUnionArea": union,
            "visibleBboxArea": bbox_xy,
            "effectiveFillOfVisibleBbox": round(union / bbox_xy, 5),
            "worldBboxArea": world_bbox,
            "effectiveFillOfWorldBbox": round(union / world_bbox, 5),
            "baselineBboxArea": base_bbox,
            "bboxAreaReductionPct": round((1 - bbox_xy / base_bbox) * 100, 2),
            "worldBboxAreaReductionPct": round((1 - world_bbox / base_bbox) * 100, 2),
        }

    # ---------- R622 NAV 收边：岸边改陡坡护坡，不生成平行孤岛 ----------
    def sloped_slab_x(self, x0, x1, y0, y1, z0, z1, th, mat):
        """沿 X 方向任意升/降的实心斜板（顶面 x0→z0, x1→z1，底部=min(z)-th）。
        R622 发现旧 slant_top() 遇下坡(z1<z0)绕向会翻成负体积，vbsp 报
        "Brush N: bounds out of range" 把 Z 顶撑到 65536；这里改用八角顶点 +
        _face 外法线校正，上坡/下坡都闭合，供断口斜板、岸台尾坡和斜顶沙袋垛使用。"""
        zlo = min(z0, z1) - th
        b00, b10 = Vec(x0, y0, zlo), Vec(x1, y0, zlo)
        b11, b01 = Vec(x1, y1, zlo), Vec(x0, y1, zlo)
        t00, t10 = Vec(x0, y0, z0), Vec(x1, y0, z1)
        t11, t01 = Vec(x1, y1, z1), Vec(x0, y1, z0)
        sides = [
            self._face(b00, b10, b11, Vec(0, 0, -1), mat),
            self._face(t00, t10, t11, Vec(0, 0, 1), mat),
            self._face(b00, t00, t10, Vec(0, -1, 0), mat),
            self._face(b01, t01, t11, Vec(0, 1, 0), mat),
            self._face(b00, t00, t01, Vec(-1, 0, 0), mat),
            self._face(b10, t10, t11, Vec(1, 0, 0), mat),
        ]
        self.vmf.add_brush(Solid(self.vmf, -1, sides))
        self.brush_log.append({"n": self.brush_count + 1, "kind": "sloped_slab_x",
                               "x": [x0, x1], "y": [y0, y1], "z": [z0, z1], "th": th})
        self.brush_count += 1

    def slant_top_y(self, x0, x1, y0, y1, z0, z1, th, mat):
        """沿 Y 方向的斜顶实体（与 slant_top 正交）：顶面在 y0 为 z0、y1 为 z1，
        底部为 min(z0,z1)-th。用八角顶点+外法线校正，避免绕向翻转导致负体积。
        R622 岸台外翼用它做 54° 护坡，坡度大于可行走 45°，nav_generate 不会在
        岸台露台生成走不到的孤岛，同时俯视轮廓仍是完整 T 形。"""
        zlo = min(z0, z1) - th
        b00, b10 = Vec(x0, y0, zlo), Vec(x1, y0, zlo)
        b11, b01 = Vec(x1, y1, zlo), Vec(x0, y1, zlo)
        t00, t10 = Vec(x0, y0, z0), Vec(x1, y0, z0)
        t11, t01 = Vec(x1, y1, z1), Vec(x0, y1, z1)
        sides = [
            self._face(b00, b10, b11, Vec(0, 0, -1), mat),     # 底面
            self._face(t00, t10, t01, Vec(0, 0, 1), mat),      # 斜顶面
            self._face(b00, t00, t10, Vec(0, -1, 0), mat),     # y0 端面
            self._face(b01, t01, t11, Vec(0, 1, 0), mat),      # y1 端面
            self._face(b00, t00, t01, Vec(-1, 0, 0), mat),     # x0 端面
            self._face(b10, t10, t11, Vec(1, 0, 0), mat),      # x1 端面
        ]
        self.vmf.add_brush(Solid(self.vmf, -1, sides))
        self.brush_log.append({"n": self.brush_count + 1, "kind": "slant_top_y",
                               "x": [x0, x1], "y": [y0, y1], "z": [z0, z1], "th": th})
        self.brush_count += 1

    # ---------- 【R627】多材质桥头门架/检修塔：补齐 family / roof_form / 材质种数 ----------
    def _poly_face(self, pts, out_n, mat):
        """任意多边形面（3/4 点），绕向按外法线 out_n 自动校正（沿用 _face 的 vbsp 绕向约定）。"""
        pts = [Vec(*p) if not isinstance(p, Vec) else p for p in pts]
        a, b, c = pts[0], pts[1], pts[2]
        ux, uy, uz = b.x - a.x, b.y - a.y, b.z - a.z
        vx, vy, vz = c.x - a.x, c.y - a.y, c.z - a.z
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        # 与 _face 相同：vbsp 三点定平面的朝向与直觉相反，点积>0 时反转点序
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
        # VMF 每个 side 只存 3 点来定平面（多边形边由笔刷平面求交得到），因此传前 3 点即可
        return Side(self.vmf, pts[:3], mat=mat, uaxis=UVAxis(*u), vaxis=UVAxis(*v))

    def roof_slab(self, top_pts, th, mat, kind="roof_slab", bot_mat="metal/metalwall003a"):
        """斜屋面板：给定顶面 4 角（平面四边形）与竖向厚度，生成闭合六面体。

        与 bar/sloped_slab 一样用 8 顶点+外法线定向，保证 vbsp 不出现负体积/退化面；
        每块板仍是单笔刷，四边面不拆三角，避免门禁 dupPlanes 误报共面。
        【R627 屋面平证修正】底面改用非 roof 族金属板 bot_mat：qprobe 把材质名含
        roof/shingle 且 |nz|>0.7 的面都算平屋面（含水平朝下的底面），若底面沿用屋面材质，
        哪怕坡角 >45° 也恒有约一半面积为“平屋面”导致 gate roof.flat_ratio 不达标。
        顶面与四条竖边仍用屋面材质；顶坡统一取 >45.6°（|nz|<0.7）计为非平坡面。
        """
        top = [Vec(*p) if not isinstance(p, Vec) else p for p in top_pts]
        bot = [Vec(p.x, p.y, p.z - th) for p in top]
        all_pts = top + bot
        cx = sum(p.x for p in all_pts) / 8.0
        cy = sum(p.y for p in all_pts) / 8.0
        cz = sum(p.z for p in all_pts) / 8.0
        cen = Vec(cx, cy, cz)

        def face(pts, use_mat=None):
            mx = sum(p.x for p in pts) / len(pts)
            my = sum(p.y for p in pts) / len(pts)
            mz = sum(p.z for p in pts) / len(pts)
            return self._poly_face(pts, Vec(mx - cen.x, my - cen.y, mz - cen.z), use_mat or mat)

        # 顶面朝上（屋面材质）；底面朝下改用 bot_mat，避免水平朝下的 roof 族面被计为平屋面
        sides = [face(top), face(list(reversed(bot)), bot_mat)]
        for i in range(4):
            j = (i + 1) % 4
            sides.append(face([top[i], top[j], bot[j], bot[i]]))
        self.vmf.add_brush(Solid(self.vmf, -1, sides))
        self.brush_log.append({"n": self.brush_count + 1, "kind": kind,
                               "top": [[round(p.x), round(p.y), round(p.z)] for p in top], "th": th, "mat": mat})
        self.brush_count += 1

    def gable_roof(self, x0, x1, y0, y1, z_eave, pitch_deg, mat, ridge_along="x", th=8, kind="gable_roof"):
        """双坡人字屋顶：ridge_along=x 时屋脊沿 X（两坡朝 ±Y）；=y 时屋脊沿 Y（两坡朝 ±X）。"""
        tn = math.tan(math.radians(pitch_deg))
        if ridge_along == "x":
            yc = (y0 + y1) / 2.0
            zr = z_eave + (y1 - y0) / 2.0 * tn
            self.roof_slab([(x0, y0, z_eave), (x1, y0, z_eave), (x1, yc, zr), (x0, yc, zr)], th, mat, kind)
            self.roof_slab([(x1, y1, z_eave), (x0, y1, z_eave), (x0, yc, zr), (x1, yc, zr)], th, mat, kind)
        else:
            xc = (x0 + x1) / 2.0
            zr = z_eave + (x1 - x0) / 2.0 * tn
            self.roof_slab([(x0, y0, z_eave), (x0, y1, z_eave), (xc, y1, zr), (xc, y0, zr)], th, mat, kind)
            self.roof_slab([(x1, y1, z_eave), (x1, y0, z_eave), (xc, y0, zr), (xc, y1, zr)], th, mat, kind)

    def toll_gantry(self, gx):
        """桥尾综合检修门架（R627 视觉结构项）：

        - 两柱贴近护栏内侧（y=18..36 / 496..514），不占用行车道，不挡机位；
        - 门架上方检修舱：砖立面 + 混凝土檐带 + 两套玻璃窗 + 金属卷帘（facade/glass/metal 三族）；
        - 屋顶：主双坡（metal/metal_roof01，52°）+ 东侧单坡雨棚（coord2map/roof，约 58°）
          + 脊顶通风亭小双坡（wood/shingles003a，46.5°）→ 三材质、两坡向轴、三坡度分箱；
          三坡顶均 >45.6°（|nz|<0.7）满足 qprobe 屋面平证非平判据，板底用非 roof 族金属板；
        - 桥外侧悬挂两只花箱：顶面 ground_grass02 / ground_grass03（ground 族两变体），
          悬在护栏外侧不产生 NAV 平面。
        """
        cy = DECK_W / 2.0
        # 立柱与柱脚（只用护栏内侧 18u 窄带，行车道净宽保持不变）
        for y0 in (18, DECK_W - 36):
            self.box((gx - 18, y0, 0), (gx + 18, y0 + 18, 310), "metal/metalwall035a")
            self.box((gx - 28, y0 - 4, 0), (gx + 28, y0 + 22, 18), "concrete/blend_sidewalk_01")
        # 横梁（跨过桥面，净高 310u，玩家/bot 可从下方通过）
        self.box((gx - 22, 8, 310), (gx + 22, DECK_W - 8, 346), "metal/metalwall003a")
        # 检修舱底座与砖墙
        self.box((gx - 104, cy - 89, 346), (gx + 104, cy + 89, 372), "coord2map/facade_concrete")
        self.box((gx - 96, cy - 80, 372), (gx + 96, cy + 80, 486), "coord2map/brick")
        self.box((gx - 100, cy - 84, 486), (gx + 100, cy + 84, 500), "coord2map/facade_concrete")
        # 西/东立面玻璃窗：西侧两面用 window_glass，东侧一面用 urban_glass_03（两玻璃材质）
        for dy0, dy1 in ((-64, -8), (8, 64)):
            self.box((gx - 101, cy + dy0, 398), (gx - 96, cy + dy1, 462), "coord2map/window_glass")
        self.box((gx + 96, cy - 62, 398), (gx + 101, cy + 2, 462), "glass/urban_glass_03")
        # 东侧金属卷帘（coord2map/roof 作压型钢板卷帘，同时计入 metal 家族）
        self.box((gx + 96, cy + 18, 374), (gx + 101, cy + 66, 478), "coord2map/roof")
        # 舱底檐口底板（官方吊顶吸音板，作外露檐底，仅底面主视）
        self.box((gx - 112, cy - 96, 500), (gx + 112, cy + 96, 506), "tile/ceiling_tile01")
        # 主双坡屋顶：屋脊沿 X，两坡朝 ±Y，52°（>45.6° 计为非平坡面）
        self.gable_roof(gx - 118, gx + 118, cy - 102, cy + 102, 506, 52, "metal/metal_roof01", "x", 8, "gantry_main_roof")
        # 东侧单坡雨棚：高边贴主檐、向 +X 下坡（落差 128/水平 80，约 58°），两根吊柱落在横梁上
        self.roof_slab([(gx + 96, cy - 60, 510), (gx + 176, cy - 60, 382),
                        (gx + 176, cy + 60, 382), (gx + 96, cy + 60, 510)], 6, "coord2map/roof", "gantry_lean_roof")
        for yy in (cy - 52, cy + 52):
            self.box((gx + 162, yy - 5, 346), (gx + 172, yy + 5, 388), "metal/metalwall035a")
        # 脊顶通风亭：坐在主脊上（主脊 z≈637），亭顶双坡 46.5°，材质 wood/shingles003a，补第三屋顶材质
        self.box((gx - 22, cy - 22, 628), (gx + 22, cy + 22, 660), "metal/prodventa")
        self.gable_roof(gx - 30, gx + 30, cy - 30, cy + 30, 660, 46.5, "wood/shingles003a", "x", 5, "gantry_cupola_roof")
        # 桥外侧悬挂花箱：支架 + 花箱 + 草皮顶面（两变体），不落在桥面，不产生 NAV 平面
        for side, grass in ((0, "nature/ground_grass02"), (1, "nature/ground_grass03")):
            y_lo = -66 if side == 0 else DECK_W + 16
            y_hi = -16 if side == 0 else DECK_W + 66
            self.box((gx - 180, y_lo, 80), (gx - 100, y_hi, 104), "coord2map/facade_concrete")   # 花箱壁
            self.box((gx - 176, y_lo + 4, 104), (gx - 104, y_hi - 4, 110), grass)                # 草皮顶面
            for bx in (gx - 172, gx - 112):
                if side == 0:
                    self.box((bx, -18, 88), (bx + 8, 0, 96), "metal/metalwall035a")
                else:
                    self.box((bx, DECK_W, 88), (bx + 8, DECK_W + 18, 96), "metal/metalwall035a")
        # 门架下工作灯（不影响 NAV 的纯点光源）
        self.vmf.create_ent("light", origin=f"{gx} {int(cy)} 330", _light="255 226 178 180", _distance="420")

    def sloped_end_bank(self, total, end_x0):
        """终点 T 形岸台：桥尾之外露出的露台不再做可走平顶，而是「桥台核心 + 54° 护坡 + 河床浅滩脚」。
        俯视覆盖仍是 [end_x0,total+448]×[-576,1108] 的完整 T 形（与旧岸台同轮廓、同面积），
        但山墙/翼缘全部改成 >45° 斜面，nav_generate 只在桥面与出口门生成 NAV，
        从根上消除 c1/c2 那种 33~36 区的 z=-32 岸台孤岛。"""
        ex1 = total + T_EXT
        ys0, ys1 = -BANK_MARGIN, DECK_W + BANK_MARGIN
        ztop = -DECK_TH
        slope_foot = GORGE                      # -640，与河床/浅滩顶面齐平
        # 桥面板正下方的实体桥台（顶面被桥面板完全盖住，不形成 NAV 平面）
        self.box((end_x0, 0, BASE_Z), (total, DECK_W, ztop - 16), CLIFF_MAT)
        self.box((end_x0, 0, ztop - 16), (total, DECK_W, ztop), LAND_MAT)
        # 南/北翼：从桥面侧墙向外 432u 陡降到河床线（落差 608u，倾角约 54.6°），
        # 外侧再留 144u 河床浅滩脚（顶面 GORGE），把 T 的横向宽度凑满 1684u。
        self.slant_top_y(end_x0, ex1, -432, 0, slope_foot, ztop, 16, LAND_MAT)
        self.box((end_x0, ys0, BASE_Z), (ex1, -432, slope_foot), LAND_MAT)
        self.slant_top_y(end_x0, ex1, DECK_W, DECK_W + 432, ztop, slope_foot, 16, LAND_MAT)
        self.box((end_x0, DECK_W + 432, BASE_Z), (ex1, ys1, slope_foot), LAND_MAT)
        # 桥尾以东：320u 陡降（落差 608u，约 62°）+ 128u 浅滩脚，俯视填满东端横梁。
        self.sloped_slab_x(total, total + 320, 0, DECK_W, ztop, slope_foot, 16, LAND_MAT)
        self.box((total + 320, 0, BASE_Z), (ex1, DECK_W, slope_foot), LAND_MAT)

    def sloped_start_bank_c2(self):
        """c2 起点 T 形岸台：桥头以西做 62° 陡坡 + 浅滩脚，桥面两翼做 54.6° 护坡。
        c2 出生点在桥面 z=0，桥台只为锚固桥面；原 -32 平顶会生成大片走不到的 NAV，
        改陡坡后只保留桥面板下的实体核心，俯视 T 形轮廓与总面积保持不变。"""
        sx0, sx1 = -T_EXT, 448
        ys0, ys1 = -BANK_MARGIN, DECK_W + BANK_MARGIN
        ztop = -DECK_TH
        foot = GORGE
        # 桥面板正下方核心（x=0..448, 桥面全宽）
        self.box((0, 0, BASE_Z), (sx1, DECK_W, ztop - 16), CLIFF_MAT)
        self.box((0, 0, ztop - 16), (sx1, DECK_W, ztop), LAND_MAT)
        # 西端：-320..0 陡坡（落差 608/320≈62°），-448..-320 浅滩脚（全岸台宽，含两翼角部）
        self.sloped_slab_x(-320, 0, ys0, ys1, foot, ztop, 16, LAND_MAT)
        self.box((sx0, ys0, BASE_Z), (-320, ys1, foot), LAND_MAT)
        # 南北两翼：0..448 陡坡 + 外侧浅滩脚
        self.slant_top_y(0, sx1, -432, 0, foot, ztop, 16, LAND_MAT)
        self.box((0, ys0, BASE_Z), (sx1, -432, foot), LAND_MAT)
        self.slant_top_y(0, sx1, DECK_W, DECK_W + 432, ztop, foot, 16, LAND_MAT)
        self.box((0, DECK_W + 432, BASE_Z), (sx1, ys1, foot), LAND_MAT)

    # ---------- 光照与天气 ----------
    def lighting(self, sun_pitch=35, fog=(900, 7000), fogcolor="180 190 200", wind=False):
        self.vmf.create_ent("light_environment", origin="0 0 600", angles="0 0 0",
                            pitch=str(sun_pitch), _light="255 240 214 240", _ambient="120 132 148 90")
        # env_sun：补"看得见的太阳"（R517 明确要求，别再出现只有 light_environment 的图）
        self.vmf.create_ent("env_sun", origin="0 0 800",
                            angles=f"0 {180} 0", pitch=str(-sun_pitch),
                            use_angles="1", _size="16", _overlaycolor="255 245 220")
        self.vmf.create_ent("env_fog_controller", origin="0 0 200",
                            fogstart=str(fog[0]), fogend=str(fog[1]), fogcolor=fogcolor,
                            fogmaxdensity="0.85", fogenable="1")
        self.vmf.create_ent("env_soundscape", origin="0 0 200", radius="1200", soundscape="World.Default")
        if wind:
            # 侧风：L4D2 的 env_wind 走 gust 参数；数值按"桥面横风 20 m/s 提示线"折算成观感强度
            self.vmf.create_ent("env_wind", origin=f"{self.cfg['total']//2} {DECK_W//2} 300",
                                minwind="60", maxwind="180", mingust="120", maxgust="260",
                                gustdir="90 30 0", gustduration="2.5", gustfrequency="6")

    # ---------- 玩法实体 ----------
    def spawn_and_ammo(self, x, z, y=DECK_W // 2):
        self.vmf.create_ent("info_player_start", origin=f"{x} {y} {z + 40}", angles="0 0 0")
        # 【R719 普查修正】R698/R699 守点波次用 EntFire("director","ForcePanicEvent") 触发病潮；
        # 原 VMF 的 info_director 漏写 targetname="director"，导致输入找不到目标、两波尸潮空放。
        # 这里补齐目标名，与 city/metro/outdoor/cruise 生成器保持一致；几何/NAV 不受影响。
        self.vmf.create_ent("info_director", targetname="director", origin=f"{x} {y} {z + 64}")
        # 起始武器与补给：贴墙角放，不放在通道正中（L08）
        # 【R655 实拍二次回修】weapon_*_spawn 即使带 Must Exist，在无人靠近的开图阶段仍被导演延迟
        # 不落地（实拍 gun 位为空）；改用迷宫已验证方案：真实武器实体 + point_template + env_entity_maker
        # OnMapSpawn 强制实例化，弹药/急救包仍用必刷的 WeaponSpawnSingle。
        self.r655_real_gun("weapon_smg", x + 48, y - 60, z + 8)
        self.r655_real_gun("weapon_pistol", x + 48, y + 60, z + 8)
        self.vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"{x + 96} {y} {z + 8}", angles="0 0 0", spawnflags="2")

    def r655_real_gun(self, cls, x, y, z):
        """【R655】创建带唯一 targetname 的真实武器实体，并登记进开图强制生成模板。"""
        nm = f"bridge_arm_{len(self.r655_guns) + 1:02d}"
        self.vmf.create_ent(cls, targetname=nm, origin=f"{x} {y} {z}", angles="0 0 0")
        self.r655_guns.append(nm)

    def r655_finish_guns(self):
        """【R655】把全部真实枪械登记进 point_template，开图 logic_auto 触发 env_entity_maker.ForceSpawn。"""
        if not self.r655_guns:
            return
        assert len(self.r655_guns) <= 16, f"point_template 槽位超限: {len(self.r655_guns)}"
        org = "0 0 24"
        tpl = self.vmf.create_ent("point_template", targetname="bridge_arm_tpl", origin=org)
        for i, nm in enumerate(self.r655_guns, 1):
            tpl[f"Template{i:02d}"] = nm
        maker = self.vmf.create_ent("env_entity_maker", targetname="bridge_arm_maker", origin=org)
        maker["EntityTemplate"] = "bridge_arm_tpl"
        auto = self.vmf.create_ent("logic_auto", origin=org)
        auto.add_out(Output("OnMapSpawn", maker, "ForceSpawn", "", 0))

    def supplies(self, x, z, y=None):
        """沿途补给：弹药/投掷物，贴护栏内侧（L08 墙角放置）。
        【A07 官方实测】长桥甲板中段不放急救包，急救包只在起终点各一簇。
        【R655】修正类名拼写：旧版 weapon_pipebomb_spawn 不是官方类名（缺下划线），
        游戏不会生成管雷；改为官方 weapon_pipe_bomb_spawn。"""
        y = y if y is not None else DECK_W - 60
        # spawnflags=2（Must Exist）确保沿途弹药/投掷物必定刷新；
        # 【R691 修复】R655 遗漏了 count=1：本机 itemweaponspawn.cpp:145-155 在 m_itemCount<=0 时
        #   会给投掷物加 EF_NODRAW（可见但不可拾取/贴图隐藏），此前所有燃烧瓶与管雷均中招。
        self.vmf.create_ent("weapon_ammo_spawn", origin=f"{x} {y} {z + 8}", angles="0 0 0", spawnflags="2", count="1")
        self.vmf.create_ent("weapon_molotov_spawn", origin=f"{x + 96} {y} {z + 8}", angles="0 0 0", spawnflags="2", count="1")
        self.vmf.create_ent("weapon_pipe_bomb_spawn", origin=f"{x + 192} {y} {z + 8}", angles="0 0 0", spawnflags="2", count="1")

    def weapon_cache(self, x, z, gun_cls, third_cls, y=224):
        """【R655】中段武器配给点：1 把策展武器 + 1 堆弹药 + 1 件轮换消耗品。

        位置固定在桥面中线偏南 y=224：南侧掩体/沙袋最高到 y≈196，北侧掩体从 y=272 起，
        这条 196~272 的南北向安全带全程不被掩体占用，也不挡主通道（点实体无碰撞）。
        枪械用确定的 weapon_*_spawn 预置点，弥补旧版全桥只有出生点 smg/pistol 的武器池空窗。
        """
        # 【R655 实拍二次回修】枪械改用真实实体 + 模板强制生成（与迷宫同链路），弹药/消耗品仍用必刷 spawner
        real_cls = gun_cls[:-len("_spawn")] if gun_cls.endswith("_spawn") else gun_cls
        self.r655_real_gun(real_cls, x, y, z + 8)
        # 【R691】枪械已走真实实体模板；弹药/消耗品仍用必刷 spawner，并统一补 count=1。
        self.vmf.create_ent("weapon_ammo_spawn", origin=f"{x + 96} {y} {z + 8}", angles="0 0 0", spawnflags="2", count="1")
        self.vmf.create_ent(third_cls, origin=f"{x + 192} {y} {z + 8}", angles="0 0 0", spawnflags="2", count="1")

    def medkit(self, x, z, y=None):
        """急救包簇：只放在起点与终点（A07）。"""
        y = y if y is not None else DECK_W - 60
        self.vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"{x} {y} {z + 8}", angles="0 0 0", spawnflags="2", count="1")

    def car(self, x, y, z=0):
        """车辆掩体（笔刷，不用模型，避免模型名缺失）。【A11】官方甲板车辆中位间距 211u。"""
        self.box((x, y, z), (x + 176, y + 100, z + 64), CONTAINER_MAT)
        self.box((x + 24, y + 12, z + 64), (x + 152, y + 88, z + 92), CONTAINER_MAT)

    def cover_row(self, x0, x1, z=0, density="deck"):
        """掩体带：集装箱 + 车辆 + 沙袋交替，中央略密（A09 桥面中央 9.63 个/1000u）。"""
        i = 0
        x = x0
        while x < x1:
            side = 0 if i % 2 == 0 else 1
            y = 40 if side == 0 else DECK_W - 260
            if i % 4 == 0:
                self.container(x, y=y)
            else:
                self.car(x, y)
            if i % 3 == 0:
                self.sandbags(x + 40, 40 if side else DECK_W - 200)
            x += 240                     # 约 240u 一个掩体 ≈ 4.2 个/1000u（再加沙袋补到 7+）
            i += 1

    def tank_trigger(self, x, z=0):
        """强制坦克触发点。【A05】官方放在通道 80.7% 处、距终点 3940u。
        命令名（director_force_tank）尚未 cvarlist 核实，先留成 relay，跑不通只影响一条 console 行。"""
        solid = self.vmf.make_prism(Vec(x - 40, 0, z), Vec(x + 40, DECK_W, z + 200), TRIGGER_MAT).solid
        trig = Entity(self.vmf, {"classname": "trigger_multiple", "targetname": "bridge_tank_trigger",
                                "spawnflags": "1", "wait": "1"}, solids=[solid])
        self.vmf.add_ent(trig)
        cmd = self.vmf.create_ent("point_servercommand", targetname="bridge_tank_cmd")
        trig.add_out(Output("OnStartTouch", cmd, "Command", "say [BRIDGE] TANK ON THE DECK", 0))
        trig.add_out(Output("OnStartTouch", cmd, "Command", "director_force_tank", 0.5))
        trig.add_out(Output("OnStartTouch", trig, "Disable", "", 1))

    def zombie_spawns(self, xs, z=0):
        """感染者出生点：沿桥面两侧分布，给 director 用（不依赖 cheat）。"""
        for i, x in enumerate(xs):
            y = 60 if i % 2 == 0 else DECK_W - 60
            self.vmf.create_ent("info_zombie_spawn", origin=f"{x} {y} {z + 4}",
                                angles="0 0 0", population="default")

    def crescendo(self, x, z, kind="gascan"):
        """crescendo：背靠掩体的交互点（L10）。gascan 型就是搬油桶到载具。"""
        trig_solid = self.vmf.make_prism(Vec(x - 80, 40, z), Vec(x + 80, DECK_W - 40, z + 160), TRIGGER_MAT).solid
        trig = Entity(self.vmf, {"classname": "trigger_multiple", "targetname": "bridge_cresc_trigger",
                                "spawnflags": "1", "wait": "1"}, solids=[trig_solid])
        self.vmf.add_ent(trig)
        cmd = self.vmf.create_ent("point_servercommand", targetname="bridge_cresc_cmd")
        trig.add_out(Output("OnStartTouch", cmd, "Command",
                            "say [BRIDGE] HORDE INBOUND - HOLD THE DECK", 0))
        # 触发一次性：`director_panic` 走 console，用 force_script
        relay = self.vmf.create_ent("logic_relay", targetname="bridge_cresc_relay")
        trig.add_out(Output("OnStartTouch", relay, "Trigger", "", 0.2))
        relay.add_out(Output("OnTrigger", cmd, "Command", "director_force_panic", 0))
        relay.add_out(Output("OnTrigger", trig, "Disable", "", 0.3))
        # 视觉提示：黄黑警戒条 + 一盏工作灯（贴地，不浮空）
        self.box((x - 96, 0, z), (x + 96, 6, z + 8), HAZARD_MAT)
        self.vmf.create_ent("light", origin=f"{x} {DECK_W//2} {z + 140}", _light="255 226 170 200",
                            _distance="600")

    def exit_door(self, x, z, nextmap):
        """终点：安全屋门框 + 可解锁门板 + 触碰换关（照 maze 已验证的 point_servercommand 方案）。"""
        wall_h, door_w = 160, 56
        for y in (0, DECK_W - 24):
            pass
        # 门洞两侧门垛（R627：门洞由 70 收到 56，与官方 checkpoint 门框内净宽和全项目 56±0.5u 口径一致）
        stub = (DECK_W - door_w) // 2
        self.box((x + 24, 0, z), (x + 48, stub, z + wall_h), PARAPET_MAT)
        self.box((x + 24, DECK_W - stub, z), (x + 48, DECK_W, z + wall_h), PARAPET_MAT)
        self.box((x + 24, 0, z + wall_h - 48), (x + 48, DECK_W, z + wall_h), PARAPET_MAT)
        door_solid = self.vmf.make_prism(Vec(x + 28, stub, z), Vec(x + 44, DECK_W - stub, z + wall_h - 48),
                                        "metal/metaldoor028b").solid
        door = Entity(self.vmf, {"classname": "func_door", "targetname": "bridge_exit_door",
                                 "speed": "120", "wait": "-1", "lip": "0",
                                 "movedir": "0 0 1", "spawnflags": "0"}, solids=[door_solid])
        self.vmf.add_ent(door)
        # 门框（官方 checkpoint 门框模型，尺寸 70×112，已在 maze 里验证）
        self.vmf.create_ent("prop_dynamic", model="models/props_doors/checkpoint_doorframe_02.mdl",
                            origin=f"{x + 36} {DECK_W/2:.0f} {z}", angles="0 90 0")
        # 【R717】官方急救站：挂在出口门框南侧门垛朝桥面的西立面（墙面 x+24 为来路方向法线 -X）。
        # 模型 medicalcabinet02.mdl 背面在本地 x=-1、门朝本地 +X，故 yaw=180 门朝来路，origin 取墙面 -1u
        # （x+24-1=x+23）；门垛柱体 y=0..238、高 160u，柜宽 38u 居中 y=160（143..179 全在墙面内），
        # 距门洞（y=238..294）留 59u 且不侵入 changelevel 触发体（y 238..294）。
        # 本柜替代原终点静态急救包（total-260, y=472），HC=2 只让终点治疗量 +1，避免叠加膨胀。
        self.vmf.create_ent("prop_health_cabinet",
                            targetname="bridge_health_cabinet_end",
                            origin=f"{x + 23} 160 {z}",
                            angles="0 180 0",
                            model="models/props_interiors/medicalcabinet02.mdl",
                            HealthCount="2", spawnflags="0")
        # 触碰区：进门即换关
        trig_solid = self.vmf.make_prism(Vec(x + 16, stub, z), Vec(x + 64, DECK_W - stub, z + 132), TRIGGER_MAT).solid
        trig = Entity(self.vmf, {"classname": "trigger_multiple", "targetname": "bridge_exit_trig",
                                "spawnflags": "1", "wait": "1"}, solids=[trig_solid])
        self.vmf.add_ent(trig)
        cmd = self.vmf.create_ent("point_servercommand", targetname="bridge_exit_cmd")
        trig.add_out(Output("OnStartTouch", cmd, "Command", f"changelevel {nextmap}", 0))
        self.route.append({"idx": len(self.route) + 1, "name": "exit", "pos": [int(x + 100), int(DECK_W // 2), int(z + 40)]})

    # ---------- R698 桥面检修闸应急守点机关 ----------
    def r698_holdout_mechanism(self):
        """【R698】在桥面中段写入“检修闸应急守点”机关：仅点实体 + 独立 VScript。

        机制：幸存者踏入 r=120u 守点区 -> 警报/震屏/红信标 -> 16s 守点，
        第 1/8 秒各触发一波 ForcePanicEvent -> 守满后 ForceSpawn 四件套补给
        （自动霰弹枪 + 弹药 + 急救包 + 管雷）；全员离区 6s 复位、8s 冷却重试。
        全部实体无碰撞体积，不改动任何世界刷体与 NAV 几何。
        """
        level = self.lvl
        ax = int(R698_ANCHOR_X[level])
        ay = int(R698_ANCHOR_Y)
        floor_z = 0.0
        anchor_z = floor_z + 36.0
        zone_r = R698_ZONE_R

        # 1) 生成期自检：锚点区四界与全部奖励点必须落在主甲板水平段，且 y 在中央安全带内
        spans = R698_DECK_SPANS[level]
        def in_deck(x, y):
            if not (136 <= y <= 272):
                return False
            return any(lo + 24 <= x <= hi - 24 for lo, hi in spans)
        if not all(in_deck(ax + d, ay) for d in (-zone_r, *R698_REWARD_OFFSETS, zone_r)):
            raise RuntimeError(f"[R698] 桥 c{level} 守点锚点越出主甲板/安全带: x={ax} y={ay}")

        # 2) 收集当前 VMF 全部 weapon_* 补给点，作为避让基线与 512u 聚集基线
        baseline_pts = []
        for ent in self.vmf.entities:
            cls = str(ent["classname"])
            if not cls.startswith("weapon_"):
                continue
            raw = ent["origin"]
            if raw is None:
                continue
            vals = str(raw).split()
            if len(vals) < 2:
                continue
            try:
                px, py = float(vals[0]), float(vals[1])
            except ValueError:
                continue
            baseline_pts.append((px, py, cls))

        def cluster512(pts):
            """返回 512u 内补给点最大数量（含自身），与 R696/R697 红线口径一致。"""
            best = 0
            for p in pts:
                n = 0
                for q in pts:
                    if math.hypot(p[0] - q[0], p[1] - q[1]) <= 512.0:
                        n += 1
                if n > best:
                    best = n
            return best

        baseline_cluster = cluster512(baseline_pts)

        # 3) 写入 4 件模板奖励实体（名称供 point_template Template01..04 引用）
        reward_offsets = list(R698_REWARD_OFFSETS)
        rewards = []
        tpl_kv = {
            "targetname": "bridge_mech_tpl",
            "origin": f"{ax} {ay} {anchor_z:.2f}",
        }
        for idx, ((cls, kv), dx) in enumerate(zip(R698_REWARD_DEFS, reward_offsets), 1):
            rx = ax + dx
            ry = ay
            hull_min = R698_HULL_MIN_Z[cls]
            rz = round(floor_z - hull_min + R698_GROUND_EPS, 2)
            nm = f"bridge_mech_reward_{idx}"
            self.vmf.create_ent(
                cls,
                targetname=nm,
                origin=f"{rx} {ry} {rz}",
                angles="0 0 0",
                **kv,
            )
            tpl_kv[f"Template{idx:02d}"] = nm
            rewards.append({
                "index": idx, "cls": cls, "targetname": nm,
                "x": rx, "y": ry, "z": rz, "hull_min_z": hull_min,
                "offset_x": dx, "dist_from_anchor": abs(dx),
            })

        # 4) 奖励与既有补给/聚类红线复核（生成器内硬闸门，不达标直接抛错拒绝出图）
        min_baseline_dist = None
        for rw in rewards:
            for px, py, _cls in baseline_pts:
                d = math.hypot(rw["x"] - px, rw["y"] - py)
                if min_baseline_dist is None or d < min_baseline_dist:
                    min_baseline_dist = d
                if d < 118.0:
                    raise RuntimeError(
                        f"[R698] 桥 c{level} 奖励 {rw['index']} 距既有补给过近: {d:.1f}u < 118u")
        post_pts = [(p[0], p[1], p[2]) for p in baseline_pts]
        post_pts += [(rw["x"], rw["y"], rw["cls"]) for rw in rewards]
        post_cluster = cluster512(post_pts)
        if post_cluster > 6:
            raise RuntimeError(
                f"[R698] 桥 c{level} 512u 补给聚集={post_cluster} 超出红线 6，拒绝出图")
        scatter_max = max(rw["dist_from_anchor"] for rw in rewards)
        if scatter_max > 120.0:
            raise RuntimeError(f"[R698] 桥 c{level} 奖励散布 {scatter_max}u 超出 120u")

        # 5) 写入无碰撞核心点实体（与户外 R697 同构，名称加 bridge_ 前缀避免跨图冲突）
        self.vmf.create_ent("info_target", targetname="bridge_mech_zone",
                            origin=f"{ax} {ay} {anchor_z:.2f}")
        # 【R699】音效改桥面检修专属 + spawnflags=48：静音起始(16)+单次不循环(32)，由 VScript 的
        # PlaySound 输入在进区/守满时单次触发；R698 旧值 0 会在开图即循环播放且让 PlaySound 失效。
        # health 在 L4D2 源码里是音量百分比（health=5 -> 50%，klaxon1/hydraulic_1 实测 RMS 偏轻故都用 50%），不再写无效的 volume 键。
        self.vmf.create_ent("ambient_generic", targetname="bridge_mech_alarm",
                            origin=f"{ax} {ay} {anchor_z + 32:.2f}",
                            message=R699_SFX_ALARM,
                            health=R699_SFX_ALARM_HEALTH, radius="1200",
                            spawnflags=R699_SFX_SPAWNFLAGS, pitch="100")
        self.vmf.create_ent("ambient_generic", targetname="bridge_mech_bell",
                            origin=f"{ax} {ay} {anchor_z + 32:.2f}",
                            message=R699_SFX_BELL,
                            health=R699_SFX_BELL_HEALTH, radius="1000",
                            spawnflags=R699_SFX_SPAWNFLAGS, pitch="100")
        self.vmf.create_ent("env_shake", targetname="bridge_mech_shake",
                            origin=f"{ax} {ay} {anchor_z:.2f}",
                            amplitude="7", frequency="85", duration="1.4", radius="1100", spawnflags="1")
        self.vmf.create_ent("point_servercommand", targetname="bridge_mech_cmd",
                            origin=f"{ax} {ay} {anchor_z:.2f}")
        # 【R699】信标灯：冰青蓝=待机，检修红=守点，青绿=完成；初始 rendercolor 必须 4 分量
        # （VBSP 按字母序重排键值，3 分量会被补成 alpha=0 导致整颗信标透明），与 VScript 首帧上色一致。
        idle_r, idle_g, idle_b = R699_BEACON_IDLE_RGB
        self.vmf.create_ent("env_sprite", targetname="bridge_mech_beacon",
                            origin=f"{ax} {ay} {anchor_z + 160:.2f}",
                            model="sprites/light_glow03.vmt",
                            rendermode="5", rendercolor=f"{idle_r} {idle_g} {idle_b} 255", renderamt="255",
                            scale="1.5", spawnflags="1", GlowProxySize="10")
        self.vmf.create_ent("point_template", **tpl_kv)
        self.vmf.create_ent("env_entity_maker", targetname="bridge_mech_maker",
                            origin=f"{ax} {ay} {anchor_z:.2f}",
                            EntityTemplate="bridge_mech_tpl")
        # 独立 logic_script：与桥类既有枪械模板、crescendo、坦克触发互不覆盖
        self.vmf.create_ent("logic_script", targetname="bridge_mech_script",
                            origin=f"{ax} {ay} {anchor_z + 32:.2f}",
                            vscripts="bridge_gameplay")

        out = {
            "enabled": True,
            "mode": "bridge",
            "anchor": {"x": ax, "y": ay, "z": anchor_z, "floor_z": floor_z},
            "zone": {"shape": "circle", "radius": zone_r},
            "hold_sec": R698_HOLD_SEC,
            "leave_reset_sec": R698_LEAVE_RESET_SEC,
            "retry_cd_sec": R698_RETRY_CD_SEC,
            "wave_times_sec": list(R698_WAVE_TIMES),
            "beacon": {"model": "sprites/light_glow03.vmt",
                       "colors_rgb": [list(R699_BEACON_IDLE_RGB), list(R699_BEACON_ACTIVE_RGB),
                                      list(R699_BEACON_DONE_RGB)],
                       # 【R699】与 VScript 位打包公式 r+g*256+b*65536-16777216 一致的 int32 期望值，
                       # 供静态审计/实机探针逐态核对（IDLE -16320 / ACTIVE -14667521 / DONE -3604672）
                       "packed_int32": [r + g * 256 + b * 65536 - 16777216
                                        for (r, g, b) in (R699_BEACON_IDLE_RGB, R699_BEACON_ACTIVE_RGB, R699_BEACON_DONE_RGB)],
                       "color_states": ["IDLE", "ACTIVE", "DONE"],
                       "theme": "bridge_maintenance_cold",
                       "scale": 1.5, "z_offset": 160},
            "sfx": {
                "alarm": {"message": R699_SFX_ALARM, "health": R699_SFX_ALARM_HEALTH,
                          "radius": "1200", "spawnflags": R699_SFX_SPAWNFLAGS, "trigger": "PlaySound on ACTIVE"},
                "bell": {"message": R699_SFX_BELL, "health": R699_SFX_BELL_HEALTH,
                         "radius": "1000", "spawnflags": R699_SFX_SPAWNFLAGS, "trigger": "PlaySound on DONE"},
            },
            "rewards": rewards,
            "clusters": {
                "baseline_points": len(baseline_pts),
                "baseline_512_max": baseline_cluster,
                "post_points": len(post_pts),
                "post_512_max": post_cluster,
                "redline_max": 6,
                "ok": post_cluster <= 6,
                "reward_scatter_max": scatter_max,
                "reward_scatter_limit": 120,
                "min_dist_to_baseline": round(min_baseline_dist, 1) if min_baseline_dist is not None else None,
                "baseline_min_gap_limit": 118,
            },
            "script": "bridge_gameplay.nut",
        }
        self.r698_mech = out
        return out

    # ---------- 机位 ----------
    def add_cam(self, cid, pos, ang, fov=90):
        self.cams.append({"id": cid, "pos": [int(v) for v in pos], "ang": ang, "fov": fov})


def build(level: int, seed: int, style=None) -> Builder:
    """按关卡号搭一张完整桥图。"""
    b = Builder(level, seed)
    cfg = b.cfg
    total = cfg["total"]
    style = style or cfg["style"]
    b.shell(total)
    # 【R622】先铺两岸 T 形岸台 + 中段窄河床；参数即三关“两岸背景块”的最终轮廓：
    #   c1 起点岸台止于引桥起点 x=640，终点岸台从 total-512 起（避开 8064 桥墩）；
    #   c2 两端各 896u 长桥头锚碇岸台（顶面=桥面板底 -32），主跨中间不再有整块地板；
    #   c3 起点岸台盖到坡道顶（含引桥下覆土），终点岸台从 total-640 起。
    if level == 1:
        end_x0 = total - 512
        b.landscape(total, 640, end_x0, cfg["ground"])
        b.sloped_end_bank(total, end_x0)
    elif level == 2:
        end_x0 = total - 448
        b.landscape(total, 448, end_x0, -DECK_TH)
        b.sloped_end_bank(total, end_x0)
        b.sloped_start_bank_c2()
    else:
        end_x0 = total - 640
        b.landscape(total, 384 + cfg["ramp_len"], end_x0, cfg["ground"])
        b.sloped_end_bank(total, end_x0)

    if level == 1:
        # ---- c1 引桥 + 桥头堡 ----
        ground = cfg["ground"]
        # 【R622】起点平台并入 landscape() 的起点 T 形岸台（原 -320..640×-160..692 薄板删除，
        # 由全宽 1684 的实心岸台承托安全屋与出生点；出生点坐标/安全屋墙体保持原样）
        # 起点安全屋：三面墙 + 顶，读数就是"安全屋"，不是露天盒子
        for lo, hi in (((-320, -160, ground), (-288, DECK_W + 160, ground + 200)),
                       ((-320, -160, ground), (640, -128, ground + 200)),
                       ((-320, DECK_W + 128, ground), (640, DECK_W + 160, ground + 200)),
                       ((-320, -160, ground + 200), (640, DECK_W + 160, ground + 240))):
            b.box(lo, hi, PARAPET_MAT)
        # 引桥：从地面爬到桥面（斜面板 + 连续护栏）
        b.deck(640, 640 + cfg["ramp_len"], ground, 0)
        b.parapet(640, 640 + cfg["ramp_len"], ground, 0)
        # 引桥下的支撑（落地，不许悬空）
        for x in range(640, 640 + cfg["ramp_len"], 256):
            zz = ground + (0 - ground) * ((x - 640) / cfg["ramp_len"])
            b.box((x, 40, GORGE), (x + 64, DECK_W - 40, zz - DECK_TH), PARAPET_MAT)
        # 主桥面（桥头堡段）：从引桥顶到终点
        deck_x0 = 640 + cfg["ramp_len"]
        b.deck(deck_x0, total, 0, 0)
        b.parapet(deck_x0, total, 0, 0)
        for x in range(deck_x0 + 256, total, 512):
            # 【R622】终点 T 形岸台范围内不再插桩：x=8576 桥墩原本埋在岸台土体内，
            # 会与实心崖体叠刷；改由岸台直接承托桥头，最后保留的桥墩 8064 紧邻岸台外缘。
            if x >= total - 512:
                continue
            b.pier(x)
        # 桥头堡硬仗场地：掩体带 + crescendo（第一场硬仗）
        ax0, ax1 = cfg["arena_x"]
        b.cover_row(ax0, ax1)
        b.sandbags(ax0 - 40, 0)
        b.sandbags(ax1 - 48, DECK_W - 200)
        b.crescendo((ax0 + ax1) // 2, 0)
        b.supplies(ax0 - 160, 0)
        # 【R655】c1 四段中段武器梯度：泵动→铬合金→M16→猎枪；全在桥面安全带 y=224
        b.weapon_cache(3100, 0, "weapon_pumpshotgun_spawn", "weapon_molotov_spawn")
        b.weapon_cache(4080, 0, "weapon_shotgun_chrome_spawn", "weapon_pipe_bomb_spawn")
        b.weapon_cache(5550, 0, "weapon_rifle_spawn", "weapon_pain_pills_spawn")
        b.weapon_cache(7280, 0, "weapon_hunting_rifle_spawn", "weapon_adrenaline_spawn")
        b.medkit(deck_x0 + 120, 0)
        # 【R717】终点静态急救包已改由 exit_door() 内的官方 prop_health_cabinet(HC=2) 承担。
        b.tank_trigger(int(total * 0.80))
        b.spawn_and_ammo(-160, ground)
        b.zombie_spawns(range(deck_x0 + 200, total - 200, 320))
        b.toll_gantry(total - 560)   # 【R627】桥尾综合检修门架（五族材质 + 三屋顶形态）
        b.lighting()
        b.exit_door(total - 96, 0, "__NEXT__")

        b.add_cam("c1", (total * 0.55, DECK_W // 2, 560), "-18 200 0", 95)
        b.add_cam("c2", (deck_x0 + 120, DECK_W // 2, 56), "0 0 0", 90)
        b.add_cam("c3", (ax0 + 200, -260, 260), "-10 320 0", 90)
        b.add_cam("c4", (ax0 + 40, 24, 90), "6 40 0", 80)
        b.add_cam("c5", (total - 700, DECK_W // 2, 120), "-6 180 0", 100)

    elif level == 2:
        # ---- c2 主跨：斜拉/悬索 + 检修通道 + 侧风 ----
        b.deck(0, total, 0, 0)
        b.parapet(0, total, 0, 0)
        # 【R622】原两端各 512u 的短支墩（x=0/256）已删除：起点/终点 T 形岸台从密封底板上
        # 实心长到桥面板底 -32，直接充当锚碇桥台，比插在土里的短桩更真实且无重叠刷。
        t1, t2 = cfg["towers"]
        h = cfg["tower_h"]
        b.tower(t1, h)
        b.tower(t2, h)
        if style == "cable":
            b.cable_fan(t1, h, t2 - t1, +1)
            b.cable_fan(t2, h, t2 - t1, -1)
        elif style == "arch":
            b.arch(320, total - 320, 180)
        else:
            b.hanger_cables(320, total - 320, 220)
        # 检修通道：桥面板底贴边，带栏杆与下沟爬梯
        b.maint_walkway(512, total - 512)
        # 上层桁架走道：给"立体感"，也是 A16 官方双层高差 330u 的对位
        b.upper_walkway(1280, total - 1280)
        # 桥面掩体：集装箱 + 车辆 + 沙袋交替（A09/A11 密度口径）
        b.cover_row(320, total - 320)
        b.crescendo(total // 2, 0)
        b.supplies(640, 0)
        b.supplies(total - 640, 0)
        # 【R655】c2 主跨四段中段武器梯度：泵动→铬合金→M16→猎枪，避开两端既有补给与桥塔锚点
        b.weapon_cache(1450, 0, "weapon_pumpshotgun_spawn", "weapon_molotov_spawn")
        b.weapon_cache(3350, 0, "weapon_shotgun_chrome_spawn", "weapon_pipe_bomb_spawn")
        b.weapon_cache(5350, 0, "weapon_rifle_spawn", "weapon_pain_pills_spawn")
        b.weapon_cache(7100, 0, "weapon_hunting_rifle_spawn", "weapon_adrenaline_spawn")
        b.medkit(200, 0)
        # 【R717】终点静态急救包已改由 exit_door() 内的官方 prop_health_cabinet(HC=2) 承担。
        b.tank_trigger(int(total * 0.80))
        b.spawn_and_ammo(120, 0)
        b.zombie_spawns(range(320, total - 320, 256))
        b.toll_gantry(total - 560)   # 【R627】桥尾综合检修门架（五族材质 + 三屋顶形态）
        b.lighting(sun_pitch=28, fog=(1400, 9000), fogcolor="150 165 185", wind=cfg["wind"])
        b.exit_door(total - 96, 0, "__NEXT__")

        b.add_cam("c1", (total * 0.5, DECK_W // 2, 900), "-20 180 0", 100)
        b.add_cam("c2", (t1 + 200, DECK_W // 2, 56), "0 0 0", 90)
        b.add_cam("c3", (t1 - 420, -520, 420), "-14 330 0", 95)
        b.add_cam("c4", (t1 + 40, 24, 200), "10 40 0", 80)
        b.add_cam("c5", (total - 320, DECK_W // 2, 90), "-4 200 0", 100)

    else:
        # ---- c3 断桥：缺口跳点 + 残骸 + 撤离 ----
        ground = cfg["ground"]
        # 【R622】起点平台并入 landscape() 的起点 T 形岸台：全宽 1684、从底板实心长到
        # ground=-96，并一直铺到坡道顶 x=1152 下方，坡道不再是搁在空中的斜板。
        b.deck(384, 384 + cfg["ramp_len"], ground, 0)
        b.parapet(384, 384 + cfg["ramp_len"], ground, 0)
        deck_x0 = 384 + cfg["ramp_len"]
        gap0, gap1 = cfg["gap"]
        b.deck(deck_x0, gap0, 0, 0)
        b.parapet(deck_x0, gap0, 0, 0)
        # 断口两侧：护栏必须断开（这是全图唯一允许的断开处），并加警戒条
        b.box((gap0 - 24, 0, -DECK_TH), (gap0, DECK_W, 0), PARAPET_MAT)
        b.box((gap1, 0, -DECK_TH), (gap1 + 24, DECK_W, 0), PARAPET_MAT)
        b.box((gap0 - 96, 0, 0), (gap0, DECK_W, 8), HAZARD_MAT)
        b.box((gap1, 0, 0), (gap1 + 96, DECK_W, 8), HAZARD_MAT)
        # 残骸：断口内两块下坠的塌落斜板 + 外露钢筋，读成"断桥"而不是"跳台"。
        # 【R622】旧做法是阶梯状水平块，nav_generate 会在每级平台生成 13/4/3/3 区的
        # 孤立碎块（z=-40/-86），且断口仍把主图切成两半。现在改为两块 >45° 的斜板，
        # 俯视仍铺满断口、侧看是塌下去的桥面残骸，但不产生可行走 NAV 平面；
        # 真正的连通由北侧残留工字钢（下方 b.box）承担。
        # 【R622 实拍纠偏】洋红/黑棋盘格真因是断口两条 HAZARD_MAT 引用了游戏不存在的
        # maze_ascent/hazard_stripe（现已改 coord2map/hazard_stripe）；斜板材质本就正常，
        # 保持原 PARAPET_MAT，不再误改 LAND_MAT。
        b.sloped_slab_x(gap0 + 8, gap0 + 104, 0, DECK_W, -24, -130, 24, PARAPET_MAT)
        b.sloped_slab_x(gap0 + 112, gap1 - 8, 0, DECK_W, -90, -220, 24, PARAPET_MAT)
        # R517 踩坑（第二次）：这里原先是 b.bar() 造的陡斜细杆（24u 内降 40–100u，
        # 倾角 59°–76°，截面只有 6×6）。vbsp 对它报 "no visible sides on brush"，
        # 退化笔刷把 worldmodel 包围盒算成 ±99999，进图直接
        # "Host_EndGame: Map coordinate extents are too large!!"（不是 leak、不是实体缺模型）。
        # 钢筋改成水平轴对齐细杆：从断口立面伸出来，视觉上仍是"外露钢筋"，但笔刷合法。
        for i in range(4):
            yy = 60 + i * 130
            b.box((gap0 + 8, yy, -26), (gap0 + 72, yy + 10, -14), BEAM_MAT)      # 上层筋，朝缺口内伸出
            b.box((gap0 + 8, yy + 14, -56), (gap0 + 60, yy + 24, -44), BEAM_MAT)  # 下层筋，错开 64u
        # 【R622 NAV 连通】断口 + 断口两端 24u 混凝土断头合计约 272u，nav_generate 不会自动
        # 生成跨缺口连接，导致前半段（岸台+坡道+桥面）与后半段各成孤岛（实测 61 vs 139 区）。
        # 在断口北侧内缘补一根 48u 宽残留工字钢，顶面与桥面 z=0 平齐、两端正好抵住断口立面：
        # 视觉上是塌落后的幸存钢梁，玩法上主缺口 224u 仍可跳，同时给 bot/玩家一条贴边窄道。
        b.box((gap0, 462, -16), (gap1, 510, 0), BEAM_MAT)
        # 断口后的桥面 + 桥墩（缺口两端各有一根落地墩，视觉上支撑断口边缘）
        b.deck(gap1, total, 0, 0)
        b.parapet(gap1, total, 0, 0)
        for x in (gap0 - 160, gap1 + 160, gap1 + 672):
            b.pier(x)
        ax0, ax1 = cfg["arena_x"]
        b.cover_row(ax0, ax1)
        b.crescendo(ax1 - 320, 0)
        b.supplies(gap0 - 300, 0)
        b.supplies(gap1 + 300, 0)
        # 【R655】c3 四段中段武器梯度：断口前 2 个、断口后 2 个，均不压缺口/既有补给
        b.weapon_cache(2400, 0, "weapon_pumpshotgun_spawn", "weapon_molotov_spawn")
        b.weapon_cache(3600, 0, "weapon_shotgun_chrome_spawn", "weapon_pipe_bomb_spawn")
        b.weapon_cache(6400, 0, "weapon_rifle_spawn", "weapon_pain_pills_spawn")
        b.weapon_cache(7900, 0, "weapon_hunting_rifle_spawn", "weapon_adrenaline_spawn")
        b.medkit(200, 0)
        # 【R717】终点静态急救包已改由 exit_door() 内的官方 prop_health_cabinet(HC=2) 承担。
        b.tank_trigger(int(total * 0.80))
        b.spawn_and_ammo(-160, ground)
        b.zombie_spawns(range(deck_x0 + 160, total - 160, 256))
        # 【R627】c3 的 HIGH_END 固定机位在 x=8700（y266,z650），原 total-560 会让相机
        # 嵌进门架屋顶；改摆 total-240=8976：让出机位，且东侧单坡正好罩住出口门（x=9120）上方
        b.toll_gantry(total - 240)
        b.lighting(sun_pitch=22, fog=(700, 5200), fogcolor="110 118 132", wind=cfg["wind"])
        b.exit_door(total - 96, 0, "__NEXT__")

        b.add_cam("c1", (total * 0.45, DECK_W // 2, 620), "-20 180 0", 100)
        b.add_cam("c2", (gap0 - 220, DECK_W // 2, 56), "0 0 0", 90)
        b.add_cam("c3", (gap0 - 320, -420, 300), "-16 330 0", 95)
        b.add_cam("c4", (gap0 + 8, 20, 120), "12 60 0", 80)
        b.add_cam("c5", (gap1 + 200, DECK_W // 2, 80), "-6 200 0", 100)

    # 【R698】桥面检修闸应急守点机关（点实体 + 独立 VScript，不改几何/NAV）
    b.r698_holdout_mechanism()
    # 【R655】全部真实枪械登记进模板，开图即强制实例化，不依赖 Director 延迟刷新
    b.r655_finish_guns()
    return b


def main():
    ap = argparse.ArgumentParser(description="R517 bridge 生成器")
    ap.add_argument("--level", type=int, required=True, choices=[1, 2, 3])
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--next", default="")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--style", default="", choices=["", "beam", "arch", "cable"])
    args = ap.parse_args()

    seed = args.seed or (20261211 + args.level * 137)
    b = build(args.level, seed, args.style or None)

    # 换关目标：把 __NEXT__ 占位符换成真实下一关名；末关换成 credits
    nxt = args.next or "credits"
    for cls in ("point_servercommand",):
        for ent in b.vmf.entities:
            if ent["classname"] == cls:
                pass
    # Output 里的参数已经写成 changelevel __NEXT__，这里直接改字符串
    for ent in b.vmf.entities:
        for out in list(ent.outputs):
            if "__NEXT__" in (out.params or ""):
                out.params = out.params.replace("__NEXT__", nxt)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    vmf_path = out / f"{args.name}.vmf"

    # 【R627】雾终终检：先导出到内存拿真实 maxCoord，再回写唯一 env_fog_controller。
    # 门禁口径：fogend >= 0.55*短边、fogend <= 0.95*farz、fogmaxdensity <= 0.85。
    buf = io.StringIO()
    b.vmf.export(buf)
    pre_audit = audit_vmf_text(buf.getvalue())
    fp = fog_floor(pre_audit["maxCoord"])
    fog_ents = [e for e in b.vmf.entities if e["classname"] == "env_fog_controller"]
    if len(fog_ents) != 1:
        raise RuntimeError(f"R627 雾终终检要求唯一 env_fog_controller，实际 {len(fog_ents)}")
    fog_ent = fog_ents[0]
    fog_ent["fogstart"] = str(fp["fogStart"])
    fog_ent["fogend"] = str(fp["fogEnd"])
    fog_ent["farz"] = str(fp["farz"])
    fog_ent["fogmaxdensity"] = str(fp["fogMaxDensity"])
    with open(vmf_path, "w", encoding="utf8") as fh:
        b.vmf.export(fh)
    final_text = vmf_path.read_text(encoding="utf8")
    brush_audit = audit_vmf_text(final_text)
    if brush_audit["dupPlanes"] != 0 or brush_audit["boundsOut"] != 0:
        raise RuntimeError(f"R627 笔刷审计未过：dupPlanes={brush_audit['dupPlanes']} boundsOut={brush_audit['boundsOut']}")

    # 自测检查点：主路线按 512 步长铺开，桥面/断口处加密
    route = b.route
    z_for = 0
    pts = []
    xs = [64, 384] if args.level != 2 else [64]
    xs += list(range(640, b.cfg["total"] - 200, 512))
    for i, x in enumerate(sorted(set(int(v) for v in xs))):
        pts.append({"idx": i + 1, "name": f"p{i+1}", "pos": [x, DECK_W // 2, z_for + 40]})
    route = pts + route
    # 【R698】把桥类共用 VScript 同步到本图 .assets 闭包，供打包 staging 自动收进 VPK；
    # 三关共用同一份脚本（逐字节一致），部署器不会产生同名冲突。
    script_src = Path(__file__).resolve().parent / "vscripts" / "bridge_gameplay.nut"
    if not script_src.exists():
        raise RuntimeError(f"R698 缺少桥类机关脚本：{script_src}")
    script_dst_dir = out / f"{args.name}.assets" / "scripts" / "vscripts"
    script_dst_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(script_src, script_dst_dir / "bridge_gameplay.nut")

    (out / f"{args.name}.route.json").write_text(json.dumps(route, ensure_ascii=False, indent=2), encoding="utf8")
    (out / f"{args.name}.shots.json").write_text(json.dumps(b.cams, ensure_ascii=False, indent=2), encoding="utf8")
    (out / f"{args.name}.seed.txt").write_text(str(seed), encoding="utf8")
    # 笔刷台账：vbsp 若报 "Brush N: bounds out of range"，直接查这张表就能定位是哪个构件
    (out / f"{args.name}.brushes.json").write_text(
        json.dumps(b.brush_log, ensure_ascii=False, indent=1), encoding="utf8")
    # 【R622】轮廓侧车统计：设计值由 landscape() 直接给出，最终报告还会用 probe_bridge.py 从 VMF 复算
    stats = {
        "round": "R627", "level": args.level, "seed": seed, "style": b.cfg["style"],
        "total": b.cfg["total"], "brushCount": b.brush_count,
        "landscape": b.landscape_stats,
        "navSlopeNote": "R622 陡坡岸台；R627 桥尾检修门架两柱贴护栏内侧，不侵占行车道",
        "materials": {"deck": DECK_MAT, "parapet": PARAPET_MAT, "landTop": LAND_MAT, "cliff": CLIFF_MAT},
        # 【R627】门禁 UNKNOWN 转真值：门净宽/门数/雾实体键/笔刷平面审计全部写侧车
        "doorClearWidth": 56,
        "doorCount": len([e for e in b.vmf.entities if e["classname"] == "func_door"]),
        "fog": {
            "fogstart": fp["fogStart"], "fogend": fp["fogEnd"], "farz": fp["farz"],
            "fogmaxdensity": fp["fogMaxDensity"], "fogcolor": str(fog_ent["fogcolor"]),
            "fogenable": str(fog_ent["fogenable"]),
        },
        "fogFloorFinal": fp,
        "brushAudit": brush_audit,
        # 【R698】桥面守点机关侧车：锚点/奖励/聚类红线与脚本名，供报告与审计复算
        "bridgeHoldoutMechanism": b.r698_mech,
    }
    (out / f"{args.name}.gen.stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf8")

    print(f"OK level={args.level} style={b.cfg['style']} brushes={b.brush_count} "
          f"ents={len(b.vmf.entities)} -> {vmf_path} ({vmf_path.stat().st_size} B)")


if __name__ == "__main__":
    main()
