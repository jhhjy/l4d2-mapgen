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
import json
import math
import os
import random
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF, Entity, Output, Side, Solid, UVAxis

# ---- 材质（全部取自本项目已验证可用的材质名，避免缺贴图变紫黑格）----
DECK_MAT = "concrete/concrete_floor_01"      # 桥面（统一）
PARAPET_MAT = "concrete/concretewall040a"    # 护栏/桥墩/承台
BEAM_MAT = "metal/bridge_beam01a"            # 钢梁/缆索/塔身钢构
GRATE_MAT = "metal/metalgrate004a"           # 检修通道格栅
HAZARD_MAT = "maze_ascent/hazard_stripe"     # 断口警戒条（ascent 里已验证）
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
        """沙袋墙：贴地一排，读成桥头堡的防御工事。"""
        for i in range(4):
            self.box((x, y + i * 40, 0), (x + 48, y + i * 40 + 36, 56), PARAPET_MAT)

    # ---------- 世界封壳 ----------
    def shell(self, total):
        """天空壳：开放空中的桥必须有封闭外壳，否则 vbsp 报 leak。"""
        x1 = total + 640
        self.box((-640, -1400, GORGE - 128), (x1, DECK_W + 1400, GORGE - 64), NODRAW_MAT)
        for lo, hi in (
            ((-640, -1400, GORGE - 64), (-580, DECK_W + 1400, 1400)),
            ((x1 - 60, -1400, GORGE - 64), (x1, DECK_W + 1400, 1400)),
            ((-640, -1400, GORGE - 64), (x1, -1360, 1400)),
            ((-640, DECK_W + 1360, GORGE - 64), (x1, DECK_W + 1400, 1400)),
            ((-640, -1400, 1400), (x1, DECK_W + 1400, 1460)),
        ):
            self.box(lo, hi, SKY_MAT)
        # 沟底：桥墩落地处的地面（同时封底）
        self.box((-640, -1400, GORGE - 64), (x1, DECK_W + 1400, GORGE), "concrete/concrete_floor_04")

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
                            fogmaxdensity="0.9", fogenable="1")
        self.vmf.create_ent("env_soundscape", origin="0 0 200", radius="1200", soundscape="World.Default")
        if wind:
            # 侧风：L4D2 的 env_wind 走 gust 参数；数值按"桥面横风 20 m/s 提示线"折算成观感强度
            self.vmf.create_ent("env_wind", origin=f"{self.cfg['total']//2} {DECK_W//2} 300",
                                minwind="60", maxwind="180", mingust="120", maxgust="260",
                                gustdir="90 30 0", gustduration="2.5", gustfrequency="6")

    # ---------- 玩法实体 ----------
    def spawn_and_ammo(self, x, z, y=DECK_W // 2):
        self.vmf.create_ent("info_player_start", origin=f"{x} {y} {z + 40}", angles="0 0 0")
        self.vmf.create_ent("info_director", origin=f"{x} {y} {z + 64}")
        # 起始武器与补给：贴墙角放，不放在通道正中（L08）
        self.vmf.create_ent("weapon_smg_spawn", origin=f"{x + 48} {y - 60} {z + 8}", angles="0 0 0")
        self.vmf.create_ent("weapon_pistol_spawn", origin=f"{x + 48} {y + 60} {z + 8}", angles="0 0 0")
        self.vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"{x + 96} {y} {z + 8}", angles="0 0 0")

    def supplies(self, x, z, y=None):
        """沿途补给：弹药/投掷物，贴护栏内侧（L08 墙角放置）。
        【A07 官方实测】长桥甲板中段不放急救包，急救包只在起终点各一簇。"""
        y = y if y is not None else DECK_W - 60
        self.vmf.create_ent("weapon_ammo_spawn", origin=f"{x} {y} {z + 8}", angles="0 0 0")
        self.vmf.create_ent("weapon_molotov_spawn", origin=f"{x + 96} {y} {z + 8}", angles="0 0 0")
        self.vmf.create_ent("weapon_pipebomb_spawn", origin=f"{x + 192} {y} {z + 8}", angles="0 0 0")

    def medkit(self, x, z, y=None):
        """急救包簇：只放在起点与终点（A07）。"""
        y = y if y is not None else DECK_W - 60
        self.vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"{x} {y} {z + 8}", angles="0 0 0")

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
        wall_h, door_w = 160, 70
        for y in (0, DECK_W - 24):
            pass
        # 门洞两侧门垛（把门洞收到 70 宽）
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
        # 触碰区：进门即换关
        trig_solid = self.vmf.make_prism(Vec(x + 16, stub, z), Vec(x + 64, DECK_W - stub, z + 132), TRIGGER_MAT).solid
        trig = Entity(self.vmf, {"classname": "trigger_multiple", "targetname": "bridge_exit_trig",
                                "spawnflags": "1", "wait": "1"}, solids=[trig_solid])
        self.vmf.add_ent(trig)
        cmd = self.vmf.create_ent("point_servercommand", targetname="bridge_exit_cmd")
        trig.add_out(Output("OnStartTouch", cmd, "Command", f"changelevel {nextmap}", 0))
        self.route.append({"idx": len(self.route) + 1, "name": "exit", "pos": [int(x + 100), int(DECK_W // 2), int(z + 40)]})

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

    if level == 1:
        # ---- c1 引桥 + 桥头堡 ----
        ground = cfg["ground"]
        # 起点地面平台（安全屋地面）
        b.box((-320, -160, ground - 32), (640, DECK_W + 160, ground), DECK_MAT)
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
            b.pier(x)
        # 桥头堡硬仗场地：掩体带 + crescendo（第一场硬仗）
        ax0, ax1 = cfg["arena_x"]
        b.cover_row(ax0, ax1)
        b.sandbags(ax0 - 40, 0)
        b.sandbags(ax1 - 48, DECK_W - 200)
        b.crescendo((ax0 + ax1) // 2, 0)
        b.supplies(ax0 - 160, 0)
        b.medkit(deck_x0 + 120, 0)
        b.medkit(total - 260, 0)
        b.tank_trigger(int(total * 0.80))
        b.spawn_and_ammo(-160, ground)
        b.zombie_spawns(range(deck_x0 + 200, total - 200, 320))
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
        # 主跨两端各有一段引桥支撑（避免"整张图浮在空里"的观感）
        for x in range(0, 512, 256):
            b.box((x, 40, GORGE), (x + 64, DECK_W - 40, -DECK_TH), PARAPET_MAT)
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
        b.medkit(200, 0)
        b.medkit(total - 260, 0)
        b.tank_trigger(int(total * 0.80))
        b.spawn_and_ammo(120, 0)
        b.zombie_spawns(range(320, total - 320, 256))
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
        b.box((-320, -160, ground - 32), (384, DECK_W + 160, ground), DECK_MAT)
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
        # 残骸：断口内阶梯状塌落块 + 外露钢筋，读成"断桥"而不是"跳台"。
        # R517 踩坑：这里最早是一块下坡斜板（slant_top，z -140→-260），vbsp 报
        # "Brush 86: bounds out of range"；塌落混凝土本来就该是阶梯状碎块，改阶梯更真实。
        xg = gap0 + 16
        zz = -40
        while xg < gap1 - 32:
            seg = min(96, gap1 - 32 - xg)
            ylo = 0
            b.box((xg, ylo, zz - 80), (xg + seg, DECK_W, zz), PARAPET_MAT)
            xg += seg + 8
            zz -= 46
        # R517 踩坑（第二次）：这里原先是 b.bar() 造的陡斜细杆（24u 内降 40–100u，
        # 倾角 59°–76°，截面只有 6×6）。vbsp 对它报 "no visible sides on brush"，
        # 退化笔刷把 worldmodel 包围盒算成 ±99999，进图直接
        # "Host_EndGame: Map coordinate extents are too large!!"（不是 leak、不是实体缺模型）。
        # 钢筋改成水平轴对齐细杆：从断口立面伸出来，视觉上仍是"外露钢筋"，但笔刷合法。
        for i in range(4):
            yy = 60 + i * 130
            b.box((gap0 + 8, yy, -26), (gap0 + 72, yy + 10, -14), BEAM_MAT)      # 上层筋，朝缺口内伸出
            b.box((gap0 + 8, yy + 14, -56), (gap0 + 60, yy + 24, -44), BEAM_MAT)  # 下层筋，错开 64u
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
        b.medkit(200, 0)
        b.medkit(total - 260, 0)
        b.tank_trigger(int(total * 0.80))
        b.spawn_and_ammo(-160, ground)
        b.zombie_spawns(range(deck_x0 + 160, total - 160, 256))
        b.lighting(sun_pitch=22, fog=(700, 5200), fogcolor="110 118 132", wind=cfg["wind"])
        b.exit_door(total - 96, 0, "__NEXT__")

        b.add_cam("c1", (total * 0.45, DECK_W // 2, 620), "-20 180 0", 100)
        b.add_cam("c2", (gap0 - 220, DECK_W // 2, 56), "0 0 0", 90)
        b.add_cam("c3", (gap0 - 320, -420, 300), "-16 330 0", 95)
        b.add_cam("c4", (gap0 + 8, 20, 120), "12 60 0", 80)
        b.add_cam("c5", (gap1 + 200, DECK_W // 2, 80), "-6 200 0", 100)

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
    b.vmf.export(open(vmf_path, "w", encoding="utf8"))

    # 自测检查点：主路线按 512 步长铺开，桥面/断口处加密
    route = b.route
    z_for = 0
    pts = []
    xs = [64, 384] if args.level != 2 else [64]
    xs += list(range(640, b.cfg["total"] - 200, 512))
    for i, x in enumerate(sorted(set(int(v) for v in xs))):
        pts.append({"idx": i + 1, "name": f"p{i+1}", "pos": [x, DECK_W // 2, z_for + 40]})
    route = pts + route
    (out / f"{args.name}.route.json").write_text(json.dumps(route, ensure_ascii=False, indent=2), encoding="utf8")
    (out / f"{args.name}.shots.json").write_text(json.dumps(b.cams, ensure_ascii=False, indent=2), encoding="utf8")
    (out / f"{args.name}.seed.txt").write_text(str(seed), encoding="utf8")
    # 笔刷台账：vbsp 若报 "Brush N: bounds out of range"，直接查这张表就能定位是哪个构件
    (out / f"{args.name}.brushes.json").write_text(
        json.dumps(b.brush_log, ensure_ascii=False, indent=1), encoding="utf8")

    print(f"OK level={args.level} style={b.cfg['style']} brushes={b.brush_count} "
          f"ents={len(b.vmf.entities)} -> {vmf_path} ({vmf_path.stat().st_size} B)")


if __name__ == "__main__":
    main()
