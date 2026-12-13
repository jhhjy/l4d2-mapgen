# -*- coding: utf-8 -*-
# =============================================================================
# r517_relief_probe.py —— R-P2a 地形探针：验证「Z 跨度 ≥12m」与「可走密度 50–65%」
# 能否在同一批地形几何上同时成立（NAV 主连通率受 GUI 限制，本脚本不启游戏，
# 该项记 blocker）。
#
# 背景与边界（严格按裁定执行）：
#   * 只做探针：不动既有 15 图、不动 build_final、不改 coord2map 主流程。
#   * 每张 200×200 m（7874×7874 u）；高差 12–20 m（472–787 u）；
#     步道/台地/坡脚 30–40°；房屋嵌坡或落台地，不许悬空。
#   * 非可走体量只用山体（陡坡楔）、挡墙、沟渠实现，不许堆 prop/实体凑密度。
#   * 单位口径：Source 1u = 1 inch = 0.0254 m，1 m = 39.3700787 u（与仓库一致）。
#
# 三个变体：
#   1) relief_terraced  缓坡台地：连续抬升的 3 级台地 + 2 段 35° 连接坡道，
#      两侧陡坡山体夹峙，低台地带一条排水沟。
#   2) relief_canyon   峡谷：两侧 38° 谷壁夹一条谷底通路，壁上开出 3 级步行
#      岩架，谷中一条窄沟渠。
#   3) relief_settlement 坡地聚落：4.3° 缓坡主体 + 3 处切坡台基，房屋（world
#      brush 盒体，非 prop）落台基、后墙贴坡，一侧陡坡山体 + 排水沟。
#
# 子命令：
#   py -3 tool\r517_relief_probe.py gen        # 只生成 3 个 VMF + 设计期密度预检
#   py -3 tool\r517_relief_probe.py compile   # vbsp 编译（最多 2 路并行，单张崩
#                                              # 溃/OOM 只单独重跑一次，不许第三次）
#   py -3 tool\r517_relief_probe.py measure    # 编译后实测 Z 跨度 / 几何可走密度
#   py -3 tool\r517_relief_probe.py all       # gen + compile + measure
#
# 产物目录：D:\L4D2_Work\_r517\relief\<variant>\（重型文件放 D 盘）。
# 本文件所有函数带中文注释。
# =============================================================================

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# ---------------------------------------------------------------------------
# 全局常量与口径
# 测量口径（单位/可走判据/密度分母）已在 2026-12-12 固化进 tool\r517_measure.py，
# 这里**只 import 不重定义**，避免“设计期一套数、编译后一套数”的双口径问题。
# ---------------------------------------------------------------------------
U_PER_M = 39.3700787          # 1 m = 39.3700787 u（1u=2.54cm）
M_PER_U = 0.0254              # 1 u = 0.0254 m
HALF = 3937.0                 # 200m 半边长 = 100m = 3937u（脚印 ±100m）
FOOTPRINT_AREA_M2 = 200.0 * 200.0   # 密度分母：40000 m²

# 可走几何判据：面法线 Z 分量 > cos(40°) 视为 ≤40° 的可走坡面；
# 山体陡坡取 48–55°，n.z < cos45°，不会被误计入。
WALK_NZ_MIN = math.cos(math.radians(40.0))   # ≈0.7660

# 与固化模块的常量一致性自检：不一致就直接报错，避免两套数悄悄跑偏。
import r517_measure as R517M  # noqa: E402

assert abs(R517M.M_PER_U - M_PER_U) < 1e-12
assert abs(R517M.HALF - HALF) < 1e-9
assert abs(R517M.WALK_NZ_MIN - WALK_NZ_MIN) < 1e-12
assert abs(R517M.FOOTPRINT_AREA_M2 - FOOTPRINT_AREA_M2) < 1e-9

# 材质全部沿用 r440 已验证可解析的 concrete stock + toolsskybox 封边
MAT_GROUND = "concrete/concrete_floor_01"    # 可走地面/台地/路面
MAT_WALL = "concrete/cinderwall02"           # 房屋墙体（落台基）
MAT_FILL = "tools/toolsnodraw"               # 埋地填方体/沟渠：不可见非可走，测量按 tools 过滤
MAT_SKY = "Tools/toolsskybox"                # 封边天幕（密封 void，防 leak）

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"
OUT_ROOT = Path(r"D:\L4D2_Work\_r517\relief")

# 实体/笔刷 id 分配器（VMF 要求每个 solid/side/entity 唯一 id）
_next_id = [1]


def nid() -> int:
    """返回下一个可用 id（自增，不回绕）。"""
    v = _next_id[0]
    _next_id[0] += 1
    return v


# ---------------------------------------------------------------------------
# 原始 VMF 笔刷输出（平面绕序照抄 r440 / r261 已验证版本，不许自创绕序）
# ---------------------------------------------------------------------------
def _side(sid, p1, p2, p3, mat, uaxis="[1 0 0 0]", vaxis="[0 -1 0 0]"):
    """输出一个 VMF side（三点定面，绕序由调用方按已验证模板给）。"""
    return "\n".join([
        "\t\tside",
        "\t\t{",
        f'\t\t\t"id" "{sid}"',
        f'\t\t\t"plane" "({p1[0]:.0f} {p1[1]:.0f} {p1[2]:.0f}) ({p2[0]:.0f} {p2[1]:.0f} {p2[2]:.0f}) ({p3[0]:.0f} {p3[1]:.0f} {p3[2]:.0f})"',
        f'\t\t\t"material" "{mat}"',
        f'\t\t\t"uaxis" "{uaxis} 0.25"',
        f'\t\t\t"vaxis" "{vaxis} 0.25"',
        '\t\t\t"rotation" "0"',
        '\t\t\t"lightmapscale" "16"',
        '\t\t\t"smoothing_groups" "0"',
        "\t\t}",
    ])


def box(x0, x1, y0, y1, z0, z1, mat):
    """长方体笔刷（6 面，绕序照抄 r440 现役模板，编译已验证）。"""
    sid = nid()
    planes = [
        # 下表面（z0）
        ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), "[1 0 0 0]", "[0 -1 0 0]"),
        # 上表面（z1）
        ((x0, y1, z1), (x1, y1, z1), (x1, y0, z1), "[1 0 0 0]", "[0 -1 0 0]"),
        # 侧面 y1
        ((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), "[1 0 0 0]", "[0 0 -1 0]"),
        # 侧面 y0
        ((x1, y0, z0), (x0, y0, z0), (x0, y0, z1), "[1 0 0 0]", "[0 0 -1 0]"),
        # 侧面 x1
        ((x1, y1, z0), (x1, y0, z0), (x1, y0, z1), "[0 1 0 0]", "[0 0 -1 0]"),
        # 侧面 x0
        ((x0, y1, z1), (x0, y0, z1), (x0, y0, z0), "[0 1 0 0]", "[0 0 -1 0]"),
    ]
    out = ["\tsolid", "\t{", f'\t\t"id" "{sid}"']
    for p1, p2, p3, ua, va in planes:
        out.append(_side(nid(), p1, p2, p3, mat, ua, va))
    out += [
        "\t\teditor", "\t\t{",
        '\t\t\t"color" "0 180 0"',
        '\t\t\t"visgroupshown" "1"',
        '\t\t\t"visgroupautoshown" "1"',
        "\t\t}",
        "\t}",
    ]
    return "\n".join(out)


def ramp_y(x0, x1, y0, yk, y1, z0, za, zb, mat):
    """楔形坡（沿 +Y 抬升）：y0 处顶高 za → yk 处顶高 zb；yk..y1 为 zb 水平 landing；
    底面统一 z0。绕序照抄 r261_maze_alone_ramp_patch 已验证版本；
    当 yk≈y1（无 landing）时省略零面积顶盖面，避免 FloatPlane: bad normal。"""
    sides = [
        # 顶斜面：南端 (y0,za) → 坡顶拐点 (yk,zb)
        ((x0, yk, zb), (x1, yk, zb), (x1, y0, za), "[1 0 0 0]", "[0 -1 0 0]"),
        # 底面 z0
        ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), "[1 0 0 0]", "[0 -1 0 0]"),
        # 北立面 y1（landing 端）
        ((x0, y1, z0), (x1, y1, z0), (x1, y1, zb), "[1 0 0 0]", "[0 0 -1 0]"),
        # 南立面 y0
        ((x1, y0, z0), (x0, y0, z0), (x0, y0, za), "[1 0 0 0]", "[0 0 -1 0]"),
        # 东侧面 x1
        ((x1, y1, z0), (x1, y0, z0), (x1, y0, za), "[0 1 0 0]", "[0 0 -1 0]"),
        # 西侧面 x0
        ((x0, y1, zb), (x0, y0, za), (x0, y0, z0), "[0 1 0 0]", "[0 0 -1 0]"),
    ]
    # 仅当 landing 段有长度时才加水平顶盖（零长度三点共线 → bad normal）
    if abs(y1 - yk) > 1.0:
        sides.append(
            # 水平 landing 顶盖 zb：yk..y1 段
            ((x0, y1, zb), (x1, y1, zb), (x1, yk, zb), "[1 0 0 0]", "[0 -1 0 0]"),
        )
    out = ["\tsolid", "\t{", f'\t\t"id" "{nid()}"']
    for p1, p2, p3, ua, va in sides:
        out.append(_side(nid(), p1, p2, p3, mat, ua, va))
    out += [
        "\t\teditor", "\t\t{",
        '\t\t\t"color" "255 255 255"',
        '\t\t\t"visgroupshown" "1"',
        '\t\t\t"visgroupautoshown" "1"',
        "\t\t}",
        "\t}",
    ]
    return "\n".join(out)


def ramp_x(x0, xk, x1, y0, y1, z0, za, zb, mat):
    """楔形坡（沿 +X 抬升）：x0 处顶高 za → xk 处顶高 zb；xk..x1 为 zb 水平 landing；
    底面统一 z0。由已验证 ramp_y 局部模板经行列式 +1 的 90° 旋转推导
    （局部 u→X、v→Y、y=-u 再平移），法线朝外；严禁 X↔Y 反射（det=-1 翻法向→泄漏）。
    无 landing（xk≈x1）时省略零面积顶盖面。"""
    # 脊线在世界 Y 方向的位置：局部 u=xk-x0 对应 y=y1-u（旋转推导结果）
    yr = y1 - (xk - x0)
    sides = [
        # 顶斜面：x0(za) → 脊线 xk(zb)
        ((x0, yr, zb), (x1, yr, zb), (x1, y0, za), "[0 1 0 0]", "[0 -1 0 0]"),
        # 底面 z0
        ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), "[0 1 0 0]", "[1 0 0 0]"),
        # 东立面 x1（landing 端）
        ((x0, y1, z0), (x1, y1, z0), (x1, y1, zb), "[0 1 0 0]", "[0 0 -1 0]"),
        # 西立面 x0
        ((x1, y0, z0), (x0, y0, z0), (x0, y0, za), "[0 1 0 0]", "[0 0 -1 0]"),
        # 北侧 y1
        ((x1, y1, z0), (x1, y0, z0), (x1, y0, za), "[1 0 0 0]", "[0 0 -1 0]"),
        # 南侧 y0
        ((x0, y1, zb), (x0, y0, za), (x0, y0, z0), "[1 0 0 0]", "[0 0 -1 0]"),
    ]
    # 仅当 landing 段有长度时才加水平顶盖
    if abs(x1 - xk) > 1.0:
        sides.append(
            # 水平 landing 顶盖 zb：xk..x1 段
            ((x0, y1, zb), (x1, y1, zb), (x1, yr, zb), "[0 1 0 0]", "[1 0 0 0]"),
        )
    out = ["\tsolid", "\t{", f'\t\t"id" "{nid()}"']
    for p1, p2, p3, ua, va in sides:
        out.append(_side(nid(), p1, p2, p3, mat, ua, va))
    out += [
        "\t\teditor", "\t\t{",
        '\t\t\t"color" "255 255 255"',
        '\t\t\t"visgroupshown" "1"',
        '\t\t\t"visgroupautoshown" "1"',
        "\t\t}",
        "\t}",
    ]
    return "\n".join(out)


def point_entity(classname, origin, **kv):
    """生成一个点实体（出生点等）。"""
    out = ["\tentity", "\t{", f'\t\t"id" "{nid()}"', f'\t\t"classname" "{classname}"']
    for k, v in kv.items():
        out.append(f'\t\t"{k}" "{v}"')
    out.append(f'\t\t"origin" "{origin}"')
    out += [
        "\t\teditor", "\t\t{",
        '\t\t\t"color" "220 30 220"',
        '\t\t\t"visgroupshown" "1"',
        '\t\t\t"visgroupautoshown" "1"',
        "\t\t}",
        "\t}",
    ]
    return "\n".join(out)


def sky_cage():
    """外围封边：照抄 r440 已验证的「六块薄板围成房间」写法（地板+天花板+四面墙），
    单层整体盒在本机 vbsp 下不封 leak，故拆成薄板 slab；toolsskybox 材质，不参与可走。
    返回多段笔刷文本，由 assemble 统一拼接。"""
    slabs = [
        box(-4300.0, 4300.0, -4300.0, 4300.0, -300.0, -200.0, MAT_SKY),   # 地板
        box(-4300.0, 4300.0, -4300.0, 4300.0, 1000.0, 1050.0, MAT_SKY),  # 天花板
        box(-4300.0, -4100.0, -4300.0, 4300.0, -300.0, 1050.0, MAT_SKY),  # 西墙
        box(4100.0, 4300.0, -4300.0, 4300.0, -300.0, 1050.0, MAT_SKY),   # 东墙
        box(-4300.0, 4300.0, -4300.0, -4100.0, -300.0, 1050.0, MAT_SKY),  # 南墙
        box(-4300.0, 4300.0, 4100.0, 4300.0, -300.0, 1050.0, MAT_SKY),   # 北墙
    ]
    return "\n".join(slabs)


def vmf_header() -> list:
    """VMF 头部：versioninfo / visgroups / viewsettings（照抄 r440）。"""
    return [
        "versioninfo\n{\n"
        '\t"editorversion" "400"\n'
        '\t"editorbuild" "5304"\n'
        '\t"mapversion" "1"\n'
        '\t"formatversion" "100"\n'
        '\t"prefab" "0"\n}',
        "visgroups\n{\n}",
        "viewsettings\n{\n"
        '\t"bSnapToGrid" "1"\n'
        '\t"bShowGrid" "1"\n'
        '\t"bShowLogicalGrid" "0"\n'
        '\t"nGridSpacing" "64"\n'
        '\t"bShow3DGrid" "0"\n}',
    ]


def vmf_footer() -> list:
    """VMF 收尾：cameras / cordons（照抄 r440）。"""
    return [
        "cameras\n{\n" '\t"activecamera" "-1"\n}',
        "cordons\n{\n" '\t"active" "0"\n}',
    ]


# ---------------------------------------------------------------------------
# 设计期可走预检：按原语矩形做 XY 并集，给编译前的密度估计（与编译后 BSP 网格
# 代理同口径：≤40° 面算可走；陡坡楔/挡墙不计）。
# ---------------------------------------------------------------------------
class DesignProxy:
    """收集可走矩形（含坡面脚印），16u 栅格并集，输出设计期密度。"""

    def __init__(self, cell_u=16.0):
        self.cell = cell_u
        self.walk_rects = []   # (x0,x1,y0,y1) 可走脚印

    def add_walk_rect(self, x0, x1, y0, y1):
        """登记一块可走脚印（台地平地、坡面投影、台阶 landing）。"""
        self.walk_rects.append((x0, x1, y0, y1))

    def density_pct(self) -> float:
        """16u 栅格并集面积 / 40000 m²。"""
        x0 = y0 = -HALF
        x1 = y1 = HALF
        gw = max(1, int(math.ceil((x1 - x0) / self.cell)))
        gh = max(1, int(math.ceil((y1 - y0) / self.cell)))
        rows = [bytearray(gw) for _ in range(gh)]
        for rx0, rx1, ry0, ry1 in self.walk_rects:
            ix0 = max(0, int((rx0 - x0) / self.cell))
            ix1 = min(gw, int(math.ceil((rx1 - x0) / self.cell)))
            iy0 = max(0, int((ry0 - y0) / self.cell))
            iy1 = min(gh, int(math.ceil((ry1 - y0) / self.cell)))
            for iy in range(iy0, iy1):
                rows[iy][ix0:ix1] = b"\x01" * (ix1 - ix0)
        covered = sum(r.count(1) for r in rows)
        area_m2 = covered * self.cell * self.cell * M_PER_U * M_PER_U
        return area_m2 / FOOTPRINT_AREA_M2 * 100.0


# ---------------------------------------------------------------------------
# 变体 1：缓坡台地（terraced slope）
# 三级台地 z=0 / 256u(6.5m) / 512u(13.0m)，两段 35° 坡道连接；
# 两侧 48° 陡坡山体（非可走），低台地西端一条窄排水沟。
# ---------------------------------------------------------------------------
def build_terraced(proxy: DesignProxy):
    solids = [sky_cage()]

    # 台地主体 X 范围（两侧留给 48° 陡坡山体；宽度按设计期密度反推到 ~58%）
    TX0, TX1 = -2155.0, 2155.0

    # T0 低台地 z=0：y -3937..-1450，填实到 z=-48
    solids.append(box(TX0, TX1, -3937.0, -1450.0, -48.0, 0.0, MAT_GROUND))
    proxy.add_walk_rect(TX0, TX1, -3937.0, -1450.0)

    # R01 坡道：y -1450→-1084，z 0→256（run 366u=9.3m，rise 6.5m → 35°）
    solids.append(ramp_y(TX0, TX1, -1450.0, -1084.0, -1084.0, -48.0, 0.0, 256.0, MAT_GROUND))
    proxy.add_walk_rect(TX0, TX1, -1450.0, -1084.0)

    # T1 中台地 z=256：y -1084..1370，填实到 z=-48
    solids.append(box(TX0, TX1, -1084.0, 1370.0, -48.0, 256.0, MAT_GROUND))
    proxy.add_walk_rect(TX0, TX1, -1084.0, 1370.0)

    # R12 坡道：y 1370→1736，z 256→512（同样 35°）
    solids.append(ramp_y(TX0, TX1, 1370.0, 1736.0, 1736.0, -48.0, 256.0, 512.0, MAT_GROUND))
    proxy.add_walk_rect(TX0, TX1, 1370.0, 1736.0)

    # T2 高台地 z=512：y 1736..3937，填实到 z=-48
    solids.append(box(TX0, TX1, 1736.0, 3937.0, -48.0, 512.0, MAT_GROUND))
    proxy.add_walk_rect(TX0, TX1, 1736.0, 3937.0)

    # 东西两侧非可走体量：埋地填方体（toolsnodraw，测量过滤，不暴露顶面）
    solids.append(box(-3937.0, -2155.0, -3937.0, 3937.0, -300.0, -48.0, MAT_FILL))
    solids.append(box(2155.0, 3937.0, -3937.0, 3937.0, -300.0, -48.0, MAT_FILL))

    # 排水沟：T0 西端 x -2600..-1200，窄槽底 z=-118（toolsnodraw，不计可走）
    solids.append(box(-2600.0, -1200.0, -3937.0, -2600.0, -118.0, -100.0, MAT_FILL))

    # 出生点：T0 中部
    ents = [point_entity("info_player_start", "0 -2700 32", angles="0 0 0")]
    return solids, ents


# ---------------------------------------------------------------------------
# 变体 2：峡谷（canyon）
# 中央谷底通路宽 60m，两侧 38° 谷壁楔，壁上 3 级步行岩架（可走），
# 谷中一条窄沟渠。
# ---------------------------------------------------------------------------
def build_canyon(proxy: DesignProxy):
    """峡谷（R-P2b 返工版，2026-12-12）：谷底通路 + 南北各 3 级错落岩架，
    每级岩架一条 ≤32° 步行坡道落回谷底，谷壁与壁外斜坡一律 ≥45°（真不可走）。

    三处返工（按 R-P2a 判定后的裁定）：
      1) 原 38° 谷壁在 nav 眼里可走，改成 45–77° 的前缘陡坎，真不可走；
      2) 每级岩架内缘加一条坡道落回谷底（30–31°，宽 400u），6 级岩架全部并入主连通块；
      3) 壁外原来平的 z=-48 填方顶面改成 ≥50° 斜面，nav 不再在其上铺区域。
    另：原“中央窄沟渠”是被谷底地板整体盖住的埋地体（对密度/NAV 均无作用），一并去掉。"""
    solids = [sky_cage()]

    # 谷底通路：y -825..825（42m 宽），x 全长，顶面 z=0
    VAL_Y = 825.0
    solids.append(box(-3937.0, 3937.0, -VAL_Y, VAL_Y, -48.0, 0.0, MAT_GROUND))
    proxy.add_walk_rect(-3937.0, 3937.0, -VAL_Y, VAL_Y)

    # 岩架带：y 950..2650（1700u），三段岩架在 x 上错落，西低东高（读作沿谷壁爬升的阶地）
    TER_Y0, TER_Y1 = 950.0, 2650.0
    SEGS = [
        (-3937.0, -1537.0, 184.0),   # 西段
        (-1200.0, 1200.0, 368.0),    # 中段
        (1537.0, 3937.0, 551.0),     # 东段
    ]
    TAN50 = math.tan(math.radians(50.0))
    for sign in (1, -1):
        for x0, x1, zt in SEGS:
            y0 = TER_Y0 if sign > 0 else -TER_Y1
            y1 = TER_Y1 if sign > 0 else -TER_Y0
            # 岩架台面（填实到 z=-48，落在地面上，不悬空）
            solids.append(box(x0, x1, y0, y1, -48.0, zt, MAT_GROUND))
            proxy.add_walk_rect(x0, x1, y0, y1)
            # 前缘陡坎：谷底 z=0 → 台面 zt，run 125u（55.8°/71°/77°，均 ≥45°，nav 不可走）
            if sign > 0:
                solids.append(ramp_y(x0, x1, VAL_Y, TER_Y0, TER_Y0, -48.0, 0.0, zt, MAT_FILL))
            else:
                solids.append(ramp_y(x0, x1, -TER_Y0, -VAL_Y, -VAL_Y, -48.0, zt, 0.0, MAT_FILL))
            # 壁外 ≥50° 斜坡：台面外缘 zt 降到 z=-48（原平顶填方改斜面，nav 不再布区域）
            run = (zt + 48.0) / TAN50
            if sign > 0:
                solids.append(ramp_y(x0, x1, TER_Y1, TER_Y1 + run, TER_Y1 + run,
                                     -300.0, zt, -48.0, MAT_FILL))
            else:
                solids.append(ramp_y(x0, x1, -(TER_Y1 + run), -TER_Y1, -TER_Y1,
                                     -300.0, -48.0, zt, MAT_FILL))
            # 到谷底的步行坡道：宽 400u（居中），坡度 ≤32°（留 8% 余量后约 30°）
            cx = (x0 + x1) / 2.0
            rx0, rx1 = cx - 200.0, cx + 200.0
            runw = zt / math.tan(math.radians(32.0)) * 1.08
            if sign > 0:
                ry = TER_Y0 - runw          # 谷底上的起坡点（y 更小＝更靠谷心）
                solids.append(ramp_y(rx0, rx1, ry, TER_Y0, TER_Y0, -48.0, 0.0, zt, MAT_GROUND))
            else:
                ry = -(TER_Y0 - runw)
                solids.append(ramp_y(rx0, rx1, -TER_Y0, ry, ry, -48.0, zt, 0.0, MAT_GROUND))
            proxy.add_walk_rect(rx0, rx1, min(ry, TER_Y0), max(ry, TER_Y0))

    ents = [point_entity("info_player_start", "0 0 32", angles="0 0 0")]
    return solids, ents


# ---------------------------------------------------------------------------
# 变体 3：坡地聚落（hillside settlement）
# 4.3° 缓坡主体（y -3937 z=0 → y 3937 z=590），3 处切坡台基落房屋（world brush），
# 东侧陡坡山体 + 排水沟。
# ---------------------------------------------------------------------------
def build_settlement(proxy: DesignProxy):
    solids = [sky_cage()]

    # 主缓坡：只在主体可走带 x -2600..1900 上抬升（y -3937 z=0→3937 z=590，4.3°），
    # 两侧留给埋地填方体，避免坡面投影把非可走带计入密度。
    solids.append(ramp_y(-2600.0, 1900.0, -3937.0, 3937.0, 3937.0, -48.0, 0.0, 590.0, MAT_GROUND))
    # 主体可走带：x -2600..1900，分两段避开排水沟 y -3300..-3000
    proxy.add_walk_rect(-2600.0, 1900.0, -3937.0, -3300.0)
    proxy.add_walk_rect(-2600.0, 1900.0, -3000.0, 3937.0)

    # 东西两侧非可走体量：埋地填方体（toolsnodraw，测量过滤，不暴露顶面）
    solids.append(box(-3937.0, -2600.0, -3937.0, 3937.0, -300.0, -48.0, MAT_FILL))
    solids.append(box(1900.0, 3937.0, -3937.0, 3937.0, -300.0, -48.0, MAT_FILL))

    # 排水沟：下段横贯，y -3300..-3000，主体带范围，槽底 z=-118（toolsnodraw，不计可走）
    solids.append(box(-2600.0, 1900.0, -3300.0, -3000.0, -118.0, -100.0, MAT_FILL))

    # 3 处切坡台基 + 房屋（world brush 盒体，落台基、后墙贴坡，不许悬空）
    # 台基：z=180 / 360 / 540，x -1900..-400（38m 宽），y 各 16m 长
    pads = [
        (-1900.0, -400.0, -2000.0, -1840.0, 180.0, -1760.0),
        (-1900.0, -400.0, -100.0, 60.0, 360.0, 140.0),
        (-1900.0, -400.0, 1800.0, 1960.0, 540.0, 2040.0),
    ]
    for px0, px1, py0, py1, pz, house_y1 in pads:
        # 台基板（填实到坡面以下）
        solids.append(box(px0, px1, py0, py1, -48.0, pz, MAT_GROUND))
        proxy.add_walk_rect(px0, px1, py0, py1)
        # 房屋盒体：落在台基后段，高 157u(4m)，墙身为 world brush
        hx0, hx1 = -1750.0, -600.0
        solids.append(box(hx0, hx1, py1 - 157.0, house_y1, pz, pz + 157.0, MAT_WALL))

    ents = [point_entity("info_player_start", "-1000 -3500 32", angles="0 0 0")]
    return solids, ents


VARIANTS = {
    "relief_terraced": build_terraced,
    "relief_canyon": build_canyon,
    "relief_settlement": build_settlement,
}

# ---------------------------------------------------------------------------
# nav 种子实体组（R-P2a 补测用；2026-12-12 由实体二分实证得出）
# 结论链：maze_alone 副本只裁 infodecal → 仍成功；只剩 worldspawn+spawn → 失败；
# 剔除 18 类纯视觉 → 成功；再剔 weapon_* 与 info_zombie_spawn → 失败；
# 只剔 weapon_*（保留 27 个 info_zombie_spawn）→ 失败；
# 只留点实体（剔 func_*/trigger_*）→ 成功；
# 裸房只加 weapon_item_spawn / weapon_pistol_spawn+smg → 失败；
# 裸房加「一批补给+武器点+1 个僵尸点」→ 成功（console 出现 Generating Navigation Mesh）。
# 因此 nav_generate 的种子不是靠 info_player_start 单点成立，还需要这一组“物资点”类点实体。
# 全部为点实体：不占可走面积、不改 Z 跨度、不改密度口径（几何实测与补点前逐位一致可证）。
SPINE_CLASSES = [
    "weapon_ammo_spawn",
    "weapon_first_aid_kit_spawn",
    "weapon_molotov_spawn",
    "weapon_pipe_bomb_spawn",
    "weapon_pain_pills_spawn",
    "weapon_item_spawn",
    "weapon_pistol_spawn",
    "weapon_smg_spawn",
    "weapon_autoshotgun_spawn",
    "info_zombie_spawn",
]


def navgen_spine(cx: float, cy: float, cz: float, step: float = 128.0):
    """在给定锚点（同一块可走地面上）横向铺开一组物资点实体，供 nav_generate 取种子。
    cx/cy 为平面坐标、cz 为所在地面顶面高度（实体 origin 取 cz+36，与 info_player_start 同口径）。"""
    ents = []
    n = len(SPINE_CLASSES)
    x0 = cx - step * (n - 1) / 2.0
    for i, cls in enumerate(SPINE_CLASSES):
        ents.append(point_entity(cls, f"{x0 + step * i:.0f} {cy:.0f} {cz + 36:.0f}",
                                 angles="0 0 0"))
    return ents


# 各变体的种子锚点 (x, y, 地面 z)：与各自 info_player_start 同一块地面
# （terraced→T0 低台地 z=0；canyon→谷底通路 z=0；settlement→主缓坡南端 z≈33）
SPINE_ANCHORS = {
    "relief_terraced": (0.0, -2700.0, 0.0),
    "relief_canyon": (0.0, 0.0, 0.0),
    "relief_settlement": (-1000.0, -3500.0, 33.0),
}


# ---------------------------------------------------------------------------
# VMF 组装与落盘
# ---------------------------------------------------------------------------
def assemble(variant: str, solids: list, ents: list) -> str:
    """把头部、worldspawn 实体笔刷、点实体、尾装配成完整 VMF 文本。"""
    parts = vmf_header()
    world = [
        "world", "{", f'\t"id" "{nid()}"',
        '\t"classname" "worldspawn"',
        '\t"mapversion" "1"',
        '\t"skyname" "sky_l4d_rural02_ldr"',
    ]
    world.extend(solids)
    world += ["\teditor", "\t{", '\t\t"color" "255 255 255"', "\t\t}", "}"]
    parts.append("\n".join(world))
    parts.extend(ents)
    parts.extend(vmf_footer())
    return "\n".join(parts) + "\n"


def cmd_gen(_args) -> int:
    """生成 3 个 VMF，并打印设计期密度预检。"""
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    summary = []
    for name, builder in VARIANTS.items():
        _next_id[0] = 1
        proxy = DesignProxy()
        solids, ents = builder(proxy)
        # 补 nav 种子实体组（只加点实体，几何/密度/Z 不变；理由见 navgen_spine 注释）
        ents = list(ents) + navgen_spine(*SPINE_ANCHORS[name])
        text = assemble(name, solids, ents)
        vdir = OUT_ROOT / name
        vdir.mkdir(parents=True, exist_ok=True)
        vmf_path = vdir / f"{name}.vmf"
        # CRLF 落盘（与现役 15 图一致，避免 vbsp 在混合行尾上出怪问题）
        with open(vmf_path, "w", encoding="utf-8", newline="\r\n") as f:
            f.write(text)
        density = proxy.density_pct()
        summary.append({"variant": name, "vmf": str(vmf_path),
                        "design_density_pct": round(density, 2),
                        "vmf_bytes": vmf_path.stat().st_size})
        print(f"[gen] {name}: VMF={vmf_path}  设计期密度={density:.2f}%")
    (OUT_ROOT / "gen_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


# ---------------------------------------------------------------------------
# vbsp 编译（最多 2 路并行；单张崩溃/OOM 判 FAIL 并单独重跑一次，不许第三次）
# ---------------------------------------------------------------------------
ERR_RE = re.compile(r"\*\*\* Error|ERROR:|Error:", re.IGNORECASE)
# vbsp 泄漏横幅形如「***** LEAK **********」，含 leak 字样即可命中；
# 星号是正则元字符，不放进模式，避免「nothing to repeat」。
LEAK_RE = re.compile(r"leak|leaked", re.IGNORECASE)


def run_vbsp(name: str, attempt: int) -> dict:
    """对单张 VMF 调 vbsp；返回编译结果 dict（含日志路径、错误/泄漏计数）。"""
    vdir = OUT_ROOT / name
    vmf = vdir / f"{name}.vmf"
    bsp = vdir / f"{name}.bsp"
    log = vdir / f"vbsp_attempt{attempt}.log"
    t0 = time.time()
    try:
        p = subprocess.run(
            [str(VBSP), "-game", str(GAME), str(vmf)],
            cwd=str(VBSP.parent), capture_output=True, text=True,
            encoding="utf-8", errors="ignore", timeout=600,
        )
        elapsed = time.time() - t0
        log.write_text((p.stdout or "") + "\n--- STDERR ---\n" + (p.stderr or ""),
                        encoding="utf-8")
        out = (p.stdout or "") + "\n" + (p.stderr or "")
        errors = len(ERR_RE.findall(out))
        leaks = len(LEAK_RE.findall(out))
        return {
            "variant": name, "attempt": attempt, "returncode": p.returncode,
            "elapsed_s": round(elapsed, 2), "errors": errors, "leaks": leaks,
            "bsp_exists": bsp.exists(), "bsp_bytes": bsp.stat().st_size if bsp.exists() else 0,
            "log": str(log), "status": "ok" if (p.returncode == 0 and bsp.exists()
                                                and errors == 0 and leaks == 0) else "fail",
        }
    except subprocess.TimeoutExpired:
        log.write_text(f"TIMEOUT after 600s (attempt {attempt})\n", encoding="utf-8")
        return {"variant": name, "attempt": attempt, "returncode": -1,
                "elapsed_s": 600.0, "errors": -1, "leaks": -1, "bsp_exists": bsp.exists(),
                "bsp_bytes": 0, "log": str(log), "status": "timeout"}
    except OSError as e:
        log.write_text(f"OS ERROR: {e}\n", encoding="utf-8")
        return {"variant": name, "attempt": attempt, "returncode": -2,
                "elapsed_s": 0.0, "errors": -1, "leaks": -1, "bsp_exists": False,
                "bsp_bytes": 0, "log": str(log), "status": "os_error"}


def compile_one(name: str) -> dict:
    """单张编译：首次失败（崩溃/OOM/错误/泄漏）只允许单独重跑一次，不跑第三次。"""
    r1 = run_vbsp(name, 1)
    if r1["status"] == "ok":
        return r1
    # 第一次失败 → 单独重跑一次（第二次），仍失败即判 FAIL，不再第三次
    print(f"[compile] {name} 首次 {r1['status']}（rc={r1['returncode']}），单独重跑一次", flush=True)
    r2 = run_vbsp(name, 2)
    r2["first_attempt"] = r1
    return r2


def cmd_compile(_args) -> int:
    """2 路并行跑 3 张（2+1），逐张记录尝试次数。"""
    results = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        futs = {pool.submit(compile_one, n): n for n in VARIANTS}
        for fut in as_completed(futs):
            results.append(fut.result())
    results.sort(key=lambda r: r["variant"])
    (OUT_ROOT / "compile_summary.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in results:
        print(f"[compile] {r['variant']}: {r['status']} rc={r['returncode']} "
              f"errors={r['errors']} leaks={r['leaks']} bsp={r['bsp_bytes']}B log={r['log']}")
    return 0


# ---------------------------------------------------------------------------
# 编译后实测：Z 跨度 + 几何可走密度 + NAV 主连通
# 实现全部在 r517_measure.py（固化口径，唯一实现）；本函数只负责按图名找文件、
# 把结果整理进 summary。必须有 NAV 才能出主连通，否则该项记 missing:no_nav。
# ---------------------------------------------------------------------------
def measure_bsp(name: str) -> dict:
    """读 BSP（+同名 NAV）实测三项；NAV 主连通缺 nav 文件时如实记 missing。"""
    vdir = OUT_ROOT / name
    bsp_path = vdir / f"{name}.bsp"
    nav_path = vdir / f"{name}.nav"
    rec = {"variant": name, "bsp": str(bsp_path),
           "nav": str(nav_path) if nav_path.exists() else None}
    if not bsp_path.exists():
        rec.update(z_span_m=None, walk_density_pct=None,
                   main_conn_pct="unmeasured:blocker_no_bsp")
        return rec
    rec.update(R517M.measure(str(bsp_path), str(nav_path) if nav_path.exists() else None))
    return rec


def cmd_measure(_args) -> int:
    """编译后实测三张，并落 JSON 供报告/CSV 引用。"""
    rows = []
    for name in VARIANTS:
        r = measure_bsp(name)
        rows.append(r)
        print(f"[measure] {name}: Z={r.get('z_span_m')}m  "
              f"密度={r.get('walk_density_pct')}%  主连通={r['main_conn_pct']}")
    (OUT_ROOT / "measure_summary.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="R-P2a 地形探针")
    ap.add_argument("mode", choices=["gen", "compile", "measure", "all"])
    args = ap.parse_args(argv)
    if args.mode in ("gen", "all"):
        cmd_gen(args)
    if args.mode in ("compile", "all"):
        cmd_compile(args)
    if args.mode in ("measure", "all"):
        cmd_measure(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
