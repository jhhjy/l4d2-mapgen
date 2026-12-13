# -*- coding: utf-8 -*-
# =============================================================================
# r518_floorplan.py —— T 阶段观察套件「离线图」样张（不吃游戏实例，纯本地解析）
#
# 输入：r517_takeover_a.bsp（BSP 几何/材质）+ 同名 .nav（NAV 区/邻接/高度）。
# 产出四张同一版式、同一比例尺口径的 PNG（长边 ≥2048px）：
#   1) r518_floorplan.png  平面图：顶视正交，NAV 可走区 / 非可走底色 / 主路径 /
#      出生点 / 终点救援 / 幸存者位 / 崖壁陡坡 + 比例尺 / 指北 / 图名 / relief 档。
#   2) r518_profile.png    Z 高度剖面：沿主路径，横轴累计距离(m)、纵轴 z(m)，标台阶与最高可走面。
#   3) r518_navheat.png    NAV 密度热力：区数栅格化，标最高/最低聚集。
#   4) r518_materials.png  材质分区：texinfo 材质归类上色，中文图例。
#
# 口径：1 u = 1 inch = 0.0254 m；1 m = 39.3700787 u。
# 只读 tool\ 与 reports\；产物写 D:\L4D2_Work\_r517\observe\。不联网、不装软件、不调游戏。
# 本文件所有函数带中文注释。
# =============================================================================

from __future__ import annotations

import json
import math
import os
import sys
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# 路径与常量
# ---------------------------------------------------------------------------
TOOL_DIR = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
sys.path.insert(0, str(TOOL_DIR))

import nav_parser  # noqa: E402  现成 NAV 解析器
from srctools.bsp import BSP     # noqa: E402  BSP 几何/材质读取

BSP_PATH = Path(r"D:\L4D2_Work\_r517\terrain\r517_takeover_a.bsp")
NAV_PATH = Path(r"D:\L4D2_Work\_r517\terrain\r517_takeover_a.nav")
# 带几何校验 JSON（水/林/崖/建筑体量的局部矩形，第二口径半透明叠加用）
BANDS_JSON = Path(r"D:\L4D2_Work\_r517\terrain\verify_terrain_bands.json")
# 【裁定34】唯一判据源：阈值/口径词一律从此文件读，脚本内不许写死判据数字
CRITERIA_JSON = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r517_criteria.json")
OUT_DIR = Path(r"D:\L4D2_Work\_r517\observe")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_criteria():
    """读 r517_criteria.json（裁定34 唯一判据源）；缺失返回空 dict，图注口径词仍按文件内嵌默认。"""
    if not CRITERIA_JSON.exists():
        return {}
    return json.loads(CRITERIA_JSON.read_text(encoding="utf-8"))

U_PER_M = 39.3700787          # 1 m = 39.3700787 u
M_PER_U = 0.0254              # 1 u = 0.0254 m
WALK_NZ_MIN = math.cos(math.radians(40.0))   # 面法线 Z > cos40° 视为 ≤40° 可走面
LONG_EDGE = 2048              # 四张图统一长边像素

# 中文字体（Windows 自带，无需安装）
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """加载微软雅黑字体；失败退回默认字体，避免崩图。"""
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    except OSError:
        return ImageFont.load_default()


# ---------------------------------------------------------------------------
# 数据加载
# ---------------------------------------------------------------------------
def load_nav():
    """解析 NAV，返回 areas 列表（含 id/center/nw/se/connect/ladder_conn）。"""
    parsed = nav_parser.parse_nav(str(NAV_PATH))
    return parsed["areas"]


def load_bsp():
    """打开 BSP，返回 (bsp 对象, 实体列表, 面列表)。"""
    bsp = BSP(str(BSP_PATH))
    ents = list(bsp.ents.entities)
    return bsp, ents, list(bsp.faces)


def load_bands():
    """读 verify_terrain_bands.json 的 bandTable（第二口径：水/林/崖/建筑体量局部矩形）。

    局部坐标原点在 relief 正方形左上角，世界中心对齐地图原点：
    local ∈ [0, sizeU]，world = local + ox，ox = oy = -sizeU/2。
    返回 (bands列表, sizeU, ox, oy)；文件缺失返回 (None, 7874, -3937, -3937) 兜底。
    """
    if not BANDS_JSON.exists():
        return None, 7874.0, -3937.0, -3937.0
    data = json.loads(BANDS_JSON.read_text(encoding="utf-8"))
    bands = data.get("bandTable", [])
    # seed0.sizeU 为正方形边长；缺失兜底 7874（与 region 边缘 ±3937 一致）
    size_u = float(data.get("seed0", {}).get("sizeU", 7874))
    ox = oy = -size_u / 2.0
    return bands, size_u, ox, oy


def component_containing(areas, adj, index_of, seed_id):
    """BFS 求含指定区 id 的连通块，返回区下标集合（用于圈出出生点孤岛）。"""
    if seed_id not in index_of:
        return set()
    start = index_of[seed_id]
    seen, q = {start}, deque([start])
    while q:
        c = q.popleft()
        for n in adj[c]:
            if n not in seen:
                seen.add(n)
                q.append(n)
    return seen


def find_entity(ents, classname: str):
    """按 classname 取第一个实体原点（None 表示缺）。"""
    for e in ents:
        if e["classname"] == classname:
            origin = e.get("origin")
            if origin:
                parts = origin.split()
                return [float(parts[0]), float(parts[1]), float(parts[2])]
    return None


# ---------------------------------------------------------------------------
# NAV 邻接与主路径（BFS：四方向连接 + 梯子连接，无向）
# ---------------------------------------------------------------------------
def build_adjacency(areas):
    """由 NAV 四方向 connect 与 ladder_conn 建无向邻接表，返回 {area_id: [邻居id]}。"""
    index_of = {a["id"]: i for i, a in enumerate(areas)}
    adj = {i: set() for i in range(len(areas))}

    def link(a_id, b_id):
        if a_id not in index_of or b_id not in index_of:
            return
        i, j = index_of[a_id], index_of[b_id]
        if i == j:
            return
        adj[i].add(j)
        adj[j].add(i)

    for a in areas:
        for direction in ("north", "east", "south", "west"):
            for other in (a.get("connect") or {}).get(direction, []) or []:
                link(a["id"], other)
        for group in (a.get("ladder_conn") or []):
            for other in group or []:
                link(a["id"], other)
    return adj, index_of


def nearest_area(areas, pt):
    """取离平面点 (x,y) 最近的 NAV 区，返回 (area, 距离u)。"""
    best, bd = None, 1e18
    for a in areas:
        d = math.hypot(a["center"][0] - pt[0], a["center"][1] - pt[1])
        if d < bd:
            bd, best = d, a
    return best, bd


def largest_component(areas, adj, index_of):
    """BFS 求最大连通块，返回其区下标集合（主图）。"""
    seen = set()
    best = set()
    for i in range(len(areas)):
        if i in seen:
            continue
        cur = set()
        q = deque([i])
        seen.add(i)
        while q:
            c = q.popleft()
            cur.add(c)
            for n in adj[c]:
                if n not in seen:
                    seen.add(n)
                    q.append(n)
        if len(cur) > len(best):
            best = cur
    return best


def nearest_in_set(areas, pt, idx_set):
    """在指定连通块下标集合内，取离平面点最近的区，返回 (area, 距离u)。"""
    best, bd = None, 1e18
    for i in idx_set:
        a = areas[i]
        d = math.hypot(a["center"][0] - pt[0], a["center"][1] - pt[1])
        if d < bd:
            bd, best = d, a
    return best, bd


def bfs_path(areas, adj, index_of, start_id, goal_id):
    """BFS 求 start→goal 的区序列（中心路径）；不可达返回 None。"""
    if start_id not in index_of or goal_id not in index_of:
        return None
    s, g = index_of[start_id], index_of[goal_id]
    prev = {s: None}
    q = deque([s])
    while q:
        cur = q.popleft()
        if cur == g:
            break
        for nxt in adj[cur]:
            if nxt not in prev:
                prev[nxt] = cur
                q.append(nxt)
    if g not in prev:
        return None
    # 回溯
    chain = []
    cur = g
    while cur is not None:
        chain.append(areas[cur])
        cur = prev[cur]
    chain.reverse()
    return chain


# ---------------------------------------------------------------------------
# 坐标变换：世界 (x,y) → 像素（世界 +y 朝北，画在图上方）
# ---------------------------------------------------------------------------
class Transform:
    """把世界包围盒等比映射到画布内，预留边距给图例/标题。"""

    def __init__(self, bounds, canvas_w, canvas_h, pad):
        # bounds = (xmin, ymin, xmax, ymax)，世界坐标
        self.xmin, self.ymin, self.xmax, self.ymax = bounds
        w = self.xmax - self.xmin
        h = self.ymax - self.ymin
        if w <= 1:
            w = 1
        if h <= 1:
            h = 1
        avail_w = canvas_w - 2 * pad
        avail_h = canvas_h - 2 * pad
        self.scale = min(avail_w / w, avail_h / h)   # px/u（等比）
        # 居中
        ox = (avail_w - w * self.scale) / 2 + pad
        oy = (avail_h - h * self.scale) / 2 + pad
        self.ox, self.oy = ox, oy
        self.canvas_w, self.canvas_h = canvas_w, canvas_h

    def px(self, x, y):
        """世界 (x,y) → 像素；y 翻转：世界北(+y)在图上方。"""
        return (
            self.ox + (x - self.xmin) * self.scale,
            self.oy + (self.ymax - y) * self.scale,
        )


def world_bounds(areas, ents, faces, margin=120.0):
    """综合 NAV 区、实体、BSP 顶点求世界包围盒，留 margin(u)。"""
    xs, ys = [], []
    for a in areas:
        xs += [a["nw"][0], a["se"][0]]
        ys += [a["nw"][1], a["se"][1]]
    for e in ents:
        o = e.get("origin")
        if o:
            p = o.split()
            if len(p) >= 2:
                xs.append(float(p[0]))
                ys.append(float(p[1]))
    for f in faces:
        for edge in f.edges:
            xs.append(edge.a[0]); ys.append(edge.a[1])
            xs.append(edge.b[0]); ys.append(edge.b[1])
    return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)


# ---------------------------------------------------------------------------
# 图1：平面图
# ---------------------------------------------------------------------------
def raster_walkable(areas, bounds, cell=16.0):
    """把 NAV 区矩形按 cell(u) 栅格化成可走集合，返回 (walkable键集, 网格行列数, 原点)。

    用栅格并集而非直接铺矩形：避免相邻大矩形重叠把空地块也涂绿，
    保证可走/非可走色块面积与实测占比对得上。
    """
    xmin, ymin, xmax, ymax = bounds
    cols = max(1, int(math.ceil((xmax - xmin) / cell)))
    rows = max(1, int(math.ceil((ymax - ymin) / cell)))
    walk = set()
    for a in areas:
        ax0, ay0 = min(a["nw"][0], a["se"][0]), min(a["nw"][1], a["se"][1])
        ax1, ay1 = max(a["nw"][0], a["se"][0]), max(a["nw"][1], a["se"][1])
        c0 = int((ax0 - xmin) / cell); c1 = int((ax1 - xmin) / cell)
        r0 = int((ymax - ay1) / cell); r1 = int((ymax - ay0) / cell)  # 北在上
        for c in range(c0, c1 + 1):
            for r in range(r0, r1 + 1):
                if 0 <= c < cols and 0 <= r < rows:
                    walk.add((c, r))
    return walk, cols, rows, cell


def draw_floorplan(areas, adj, index_of, ents, faces, path_chain, spawn, rescue_pts,
                   island_set=None, island_seed_id=None):
    """顶视正交平面图（【裁定29#7】L1 单一口径：只画 NAV 栅格覆盖）。

    可走/非可走色块 = NAV 区栅格并集；几何口径另出 r518_walkgeom.png，不在此图出现。
    """
    bounds = world_bounds(areas, ents, faces)
    W = LONG_EDGE
    H = int(LONG_EDGE * 0.82)
    pad = 90
    img = Image.new("RGB", (W, H), (24, 26, 30))
    d = ImageDraw.Draw(img)
    tr = Transform(bounds, W, H, pad)

    # --- 分析窗口：以 NAV 网络包围盒为可走窗口，窗口外全算非可走 ---
    nx0 = min(a["nw"][0] for a in areas); nx1 = max(a["se"][0] for a in areas)
    ny0 = min(a["nw"][1] for a in areas); ny1 = max(a["se"][1] for a in areas)
    win = (nx0, ny0, nx1, ny1)
    walk, cols, rows, cell = raster_walkable(areas, win)

    # --- 非可走空地底色：压暗（深炭灰），与亮绿拉开对比，手机小屏不糊 ---
    (wx0, wy0) = tr.px(win[0], win[3])
    (wx1, wy1) = tr.px(win[2], win[1])
    d.rectangle([min(wx0, wx1), min(wy0, wy1), max(wx0, wx1), max(wy0, wy1)],
                 fill=(38, 36, 34))

    # --- 可走区：栅格并集按行合并成横条画亮饱和绿 ---
    for r in range(rows):
        run_start = None
        for c in range(cols + 1):
            on = (c, r) in walk
            if on and run_start is None:
                run_start = c
            elif not on and run_start is not None:
                x_a = win[0] + run_start * cell
                x_b = win[0] + c * cell
                y_a = win[3] - (r + 1) * cell
                y_b = win[3] - r * cell
                (px0, py0) = tr.px(x_a, y_b)
                (px1, py1) = tr.px(x_b, y_a)
                d.rectangle([min(px0, px1), min(py0, py1), max(px0, px1), max(py0, py1)],
                            fill=(88, 206, 108))
                run_start = None
    # 记录可走/非可走格数供回执
    walk_cells = len(walk)
    total_cells = cols * rows

    # 【裁定29#7】L1 主图只保留 NAV 单一口径：不带几何叠加、不写第二口径数字。
    # 几何口径另出独立图 r518_walkgeom.png，两图并列、不合并。

    # --- 出生点孤岛（未接通）：红虚线圈 + 标注，不许画成已连通 ---
    if island_set:
        iso_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        id_ = ImageDraw.Draw(iso_layer)
        for i in island_set:
            a = areas[i]
            (ix0, iy0) = tr.px(min(a["nw"][0], a["se"][0]), max(a["nw"][1], a["se"][1]))
            (ix1, iy1) = tr.px(max(a["nw"][0], a["se"][0]), min(a["nw"][1], a["se"][1]))
            id_.rectangle([min(ix0, ix1), min(iy0, iy1), max(ix0, ix1), max(iy0, iy1)],
                          outline=(255, 90, 90, 230), width=3)
        img.paste(Image.alpha_composite(img.convert("RGBA"), iso_layer).convert("RGB"), (0, 0))
        d = ImageDraw.Draw(img)
        # 孤岛几何中心写未接通标注（标签放到框左侧，避开圈内的出生点/队友位）
        cx = sum(areas[i]["center"][0] for i in island_set) / len(island_set)
        cy = sum(areas[i]["center"][1] for i in island_set) / len(island_set)
        icx, icy = tr.px(cx, cy)
        d.line([(icx - 10, icy), (icx - 150, icy - 30)], fill=(255, 120, 120), width=2)
        d.text((icx - 330, icy - 52), "出生点未接通", font=font(24, True), fill=(255, 120, 120))
        d.text((icx - 330, icy - 22), f"（孤岛 {len(island_set)} 区，区{island_seed_id}）",
               font=font(18), fill=(255, 160, 160))

    # --- 建筑体量：立面/金属/玻璃/商铺/瓷砖面投影填深棕，作为非可走占位 ---
    BUILDING_CATS = {"建筑立面", "金属墙板", "玻璃/幕墙", "亮窗", "商铺门面", "瓷砖/面砖"}
    bld_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bld_layer)
    for f in faces:
        cat, _ = material_category((f.texinfo.mat or "").casefold())
        if cat not in BUILDING_CATS:
            continue
        poly = []
        for edge in f.edges:
            poly.append(tr.px(edge.a[0], edge.a[1]))
        if len(poly) >= 3:
            bd.polygon(poly, fill=(72, 56, 46, 200))
    img.paste(Image.alpha_composite(img.convert("RGBA"), bld_layer).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img)

    # --- 崖壁/陡坡面（n.z ≤ cos40）：暗红描边填充，标出不可走陡面 ---
    steep_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(steep_layer)
    for f in faces:
        n = f.plane.normal
        if n.z > WALK_NZ_MIN:
            continue  # 可走缓面不画红
        poly = []
        for edge in f.edges:
            poly.append(tr.px(edge.a[0], edge.a[1]))
        if len(poly) >= 3:
            sd.polygon(poly, fill=(178, 74, 62, 120))
    img.paste(Image.alpha_composite(img.convert("RGBA"), steep_layer).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img)

    # --- 主路径：沿区中心连线，粗白线描边 + 亮色内线 ---
    if path_chain:
        pts = [tr.px(a["center"][0], a["center"][1]) for a in path_chain]
        d.line(pts, fill=(40, 40, 40), width=9, joint="curve")
        d.line(pts, fill=(255, 210, 70), width=4, joint="curve")

    # --- 路径起点（主块内离出生点最近区，白环 + 引线，避免与出生点叠在一起）---
    if path_chain:
        ps = path_chain[0]["center"]
        px0, py0 = tr.px(ps[0], ps[1])
        d.ellipse([px0 - 12, py0 - 12, px0 + 12, py0 + 12], outline=(255, 255, 255), width=3)
        # 引线拉到右下方写标签，避开标记本身
        ltx, lty = px0 + 70, py0 + 46
        d.line([(px0 + 12, py0), (ltx - 6, lty)], fill=(235, 240, 255), width=2)
        d.text((ltx, lty - 12), "路径起点", font=font(22), fill=(235, 240, 255))

    # --- 出生点实体（落在未接通孤岛，品红空心点 + 引线，不画成已到达）---
    if spawn:
        sx, sy = tr.px(spawn[0], spawn[1])
        d.ellipse([sx - 14, sy - 14, sx + 14, sy + 14], outline=(255, 90, 160), width=4)
        # 文字由孤岛统一标注（避免与圈内队友位/孤岛标签重叠），此处只画品红空心点

    # --- 终点/救援点（红方）---
    for rp in rescue_pts:
        rx, ry = tr.px(rp[0], rp[1])
        d.rectangle([rx - 12, ry - 12, rx + 12, ry + 12], fill=(220, 70, 70), outline=(255, 255, 255), width=3)
    if rescue_pts:
        rcx = sum(p[0] for p in rescue_pts) / len(rescue_pts)
        rcy = sum(p[1] for p in rescue_pts) / len(rescue_pts)
        rpx, rpy = tr.px(rcx, rcy)
        d.text((rpx + 18, rpy - 10), "终点/救援", font=font(26, True), fill=(255, 230, 230))

    # --- 幸存者队友位（小蓝点）---
    for e in ents:
        if e["classname"] == "info_survivor_position":
            p = e["origin"].split()
            px, py = tr.px(float(p[0]), float(p[1]))
            d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(90, 150, 240), outline=(255, 255, 255), width=1)

    # --- 指北箭头（右上）---
    nx, ny = W - 150, 150
    d.line([(nx, ny + 60), (nx, ny - 40)], fill=(240, 240, 240), width=4)
    d.polygon([(nx, ny - 60), (nx - 14, ny - 30), (nx + 14, ny - 30)], fill=(240, 240, 240))
    d.text((nx - 10, ny + 68), "N", font=font(30, True), fill=(240, 240, 240))

    # --- 图名与档位 ---
    d.text((pad, 30), "r517_takeover_a  平面图", font=font(40, True), fill=(255, 255, 255))
    # 【裁定34】副标题只写可溯源事实：relief 档来自 verify_terrain_bands.json 的 meta.task；
    # 栅格步距 16u 与判据文件 hard_gates_每图.地面层密度口径的「16 u 步距」一致；
    # 删去无来源的 seed=701 与「裁定7 接管」叙述（判据/数据源查不到，不留图上）。
    d.text((pad, 86), "relief=terraced（来源 verify_terrain_bands.json · meta.task）· NAV 栅格步距 16u",
           font=font(22), fill=(200, 205, 215))
    # 【裁定29#7】L1 主图单一口径：只写 NAV 栅格，不出现几何口径数字。
    wp = round(walk_cells / total_cells * 100, 2) if total_cells else 0.0
    d.text((pad, 124),
           f"NAV 口径：可走 {wp:.2f}%（栅格 {walk_cells:,}/{total_cells:,} 格）",
           font=font(22, True), fill=(255, 224, 150))

    # --- 比例尺：单独放左下角，不与图例重叠 ---
    target_m = 100.0
    bar_u = target_m * U_PER_M
    bar_px = bar_u * tr.scale
    bx0, by0 = pad + 40, H - 80
    bx1 = bx0 + bar_px
    d.line([(bx0, by0), (bx1, by0)], fill=(240, 240, 240), width=6)
    d.line([(bx0, by0 - 10), (bx0, by0 + 10)], fill=(240, 240, 240), width=4)
    d.line([(bx1, by0 - 10), (bx1, by0 + 10)], fill=(240, 240, 240), width=4)
    d.text((bx0, by0 + 14), f"{target_m:.0f} m", font=font(24, True), fill=(240, 240, 240))

    # --- 图例：右侧竖列，与左下角比例尺分开 ---
    lx, ly = W - 470, pad + 150
    # 【裁定29#7】图例只列主图实际出现的 NAV 口径要素，不带几何条目。
    legend = [
        ((88, 206, 108, 255), "可走区（NAV 栅格覆盖）"),
        ((38, 36, 34, 255), "非可走空地（NAV 未覆盖）"),
        ((128, 96, 62, 255), "建筑体量（BSP 立面投影，不可进入）"),
        ((178, 74, 62, 255), "陡坡面（不可走）"),
        ((255, 210, 70, 255), "主路径（主块内起点 → 终点）"),
        ((255, 90, 160, 255), "出生点（未接通孤岛）"),
        ((220, 70, 70, 255), "终点/救援"),
        ((90, 150, 240, 255), "幸存者队友位"),
    ]
    for color, label in legend:
        d.rectangle([lx, ly, lx + 26, ly + 18], fill=color[:3], outline=(255, 255, 255), width=1)
        d.text((lx + 38, ly - 2), label, font=font(20), fill=(225, 228, 235))
        ly += 38

    out = OUT_DIR / "r518_floorplan.png"
    img.save(out)
    ratio = {
        "walk_cells": walk_cells,
        "total_cells": total_cells,
        "walk_pct": round(walk_cells / total_cells * 100, 2) if total_cells else 0.0,
    }
    return out, tr, ratio


# ---------------------------------------------------------------------------
# 图1b：几何可走面图（带几何口径，独立成图，不与 NAV 口径混用）
# ---------------------------------------------------------------------------
def draw_geometric(bands, size_u, ox, oy):
    """按 verify_terrain_bands.json 的带矩形画几何可走面图。

    【裁定29#7】此图只讲带几何口径：非可走 = 水/林/崖/建筑体量面积和；
    图上不出现 NAV 91.29% 那套数字。分母用 bandTable 的 areaU2 求和。
    """
    W = LONG_EDGE
    H = int(LONG_EDGE * 0.82)
    pad = 90
    img = Image.new("RGB", (W, H), (24, 26, 30))
    d = ImageDraw.Draw(img)

    # 几何图用局部坐标系直画（0..sizeU），不做世界偏移对齐——
    # 本图只表达带几何可走/不可走的布局与面积比，世界坐标对齐留待实拍校点。
    g_bounds = (0.0, 0.0, size_u, size_u)
    tr = Transform(g_bounds, W, H, pad)

    # 按 use 上色（实色，非叠加）
    USE_COLORS = {
        "walk": (88, 206, 108),
        "water": (70, 128, 196),
        "forest": (58, 108, 66),
        "cliff": (168, 84, 72),
        "building": (128, 96, 62),
    }
    for b in bands:
        use = b.get("use", "")
        color = USE_COLORS.get(use, (130, 130, 130))
        # 注意：rect 顺序是 [x0, x1, y0, y1]（x 对在前、y 对在后），不是 x0,y0,x1,y1
        lx0, lx1, ly0, ly1 = b["rect"]
        (bx0, by0) = tr.px(min(lx0, lx1), max(ly0, ly1))
        (bx1, by1) = tr.px(max(lx0, lx1), min(ly0, ly1))
        d.rectangle([min(bx0, bx1), min(by0, by1), max(bx0, bx1), max(by0, by1)],
                    fill=color, outline=(24, 26, 30), width=2)

    # 面积分母：直接对 bandTable 的 areaU2 求和（来源 verify_terrain_bands.json）
    walk_u2 = sum(b.get("areaU2", 0) for b in bands if b.get("walkable", True))
    unwalk_u2 = sum(b.get("areaU2", 0) for b in bands if not b.get("walkable", True))
    total_u2 = walk_u2 + unwalk_u2
    unwalk_pct = unwalk_u2 / total_u2 * 100 if total_u2 else 0.0

    # 图名与档位（只写几何口径，不出现 NAV 数字）
    d.text((pad, 30), "r517_takeover_a  几何可走面图", font=font(40, True), fill=(255, 255, 255))
    d.text((pad, 86), "relief=terraced · 带几何口径（水/林/崖/建筑体量）· 来源 verify_terrain_bands.json",
           font=font(22), fill=(200, 205, 215))
    d.text((pad, 124),
           f"带几何口径：非可走 {unwalk_pct:.2f}%（{unwalk_u2:,.0f}/{total_u2:,.0f} u²）",
           font=font(22, True), fill=(255, 224, 150))

    # 比例尺（100 m，与主图同口径）
    target_m = 100.0
    bar_u = target_m * U_PER_M
    bar_px = bar_u * tr.scale
    bx0, by0 = pad + 40, H - 80
    bx1 = bx0 + bar_px
    d.line([(bx0, by0), (bx1, by0)], fill=(240, 240, 240), width=6)
    d.line([(bx0, by0 - 10), (bx0, by0 + 10)], fill=(240, 240, 240), width=4)
    d.line([(bx1, by0 - 10), (bx1, by0 + 10)], fill=(240, 240, 240), width=4)
    d.text((bx0, by0 + 14), f"{target_m:.0f} m", font=font(24, True), fill=(240, 240, 240))

    # 指北箭头（右上）
    nx, ny = W - 150, 150
    d.line([(nx, ny + 60), (nx, ny - 40)], fill=(240, 240, 240), width=4)
    d.polygon([(nx, ny - 60), (nx - 14, ny - 30), (nx + 14, ny - 30)], fill=(240, 240, 240))
    d.text((nx - 10, ny + 68), "N", font=font(30, True), fill=(240, 240, 240))

    # 图例（右侧竖列）
    lx, ly = W - 470, pad + 150
    legend = [
        ((88, 206, 108, 255), "可走带（几何 walk）"),
        ((70, 128, 196, 255), "水体（不可走）"),
        ((58, 108, 66, 255), "林地（不可走）"),
        ((168, 84, 72, 255), "崖壁（不可走）"),
        ((128, 96, 62, 255), "建筑体量（不可走）"),
    ]
    for color, label in legend:
        d.rectangle([lx, ly, lx + 26, ly + 18], fill=color[:3], outline=(255, 255, 255), width=1)
        d.text((lx + 38, ly - 2), label, font=font(20), fill=(225, 228, 235))
        ly += 38

    out = OUT_DIR / "r518_walkgeom.png"
    img.save(out)
    return out, {"walk_u2": walk_u2, "unwalk_u2": unwalk_u2,
                 "total_u2": total_u2, "unwalk_pct": round(unwalk_pct, 2)}


# ---------------------------------------------------------------------------
# 图2：Z 高度剖面（沿主路径）
# ---------------------------------------------------------------------------
def draw_profile(path_chain, tr):
    """沿主路径区中心做累计距离-z 台阶剖面，标最高可走面。"""
    if not path_chain:
        return None
    W, H = LONG_EDGE, 1200
    pad = 110
    img = Image.new("RGB", (W, H), (24, 26, 30))
    d = ImageDraw.Draw(img)

    # 累计距离（u）与 z（u）
    xs, zs, cum = [], [], 0.0
    prev = None
    for a in path_chain:
        if prev is not None:
            cum += math.hypot(a["center"][0] - prev["center"][0], a["center"][1] - prev["center"][1])
        xs.append(cum)
        zs.append(a["center"][2])
        prev = a

    dmax = xs[-1] if xs[-1] > 1 else 1.0
    zmin, zmax = min(zs), max(zs)
    zpad_u = (zmax - zmin) * 0.15 + 20
    zmin -= zpad_u
    zmax += zpad_u

    def px(xu, zu):
        return (pad + xu / dmax * (W - 2 * pad),
                H - pad - (zu - zmin) / (zmax - zmin) * (H - 2 * pad))

    # 坐标框
    d.rectangle([pad, pad, W - pad, H - pad], outline=(120, 125, 135), width=2)

    # 台阶折线（先横走平、到边界再竖跳变，画出 tread/riser 台阶，不用曲线平滑）
    step = [(xs[0], zs[0])]
    for i in range(1, len(xs)):
        step.append((xs[i], zs[i - 1]))  # 水平走到本段边界
        step.append((xs[i], zs[i]))       # 竖向跳到本区高度
    pts = [px(x, z) for x, z in step]
    d.line(pts, fill=(90, 190, 120), width=4, joint="curve")
    # 填充线下面积
    poly = [pts[0]] + pts + [pts[-1]]
    base_y = px(0, zmin)[1]
    poly.append((pts[-1][0], base_y))
    poly.append((pts[0][0], base_y))
    d.polygon(poly, fill=(74, 166, 96, 60))

    # 最高可走面标记
    iz = zs.index(max(zs))
    hx, hz = px(xs[iz], zs[iz])
    d.ellipse([hx - 10, hz - 10, hx + 10, hz + 10], fill=(255, 210, 70), outline=(255, 255, 255), width=2)
    d.text((hx + 16, hz - 12), f"最高可走面 {max(zs)*M_PER_U:.2f} m", font=font(24, True), fill=(255, 230, 150))

    # 坐标轴标注（距离 m / z m）
    for i in range(0, 11):
        xu = dmax * i / 10
        x, _ = px(xu, zmin)
        d.line([(x, H - pad), (x, H - pad + 8)], fill=(180, 185, 195), width=2)
        d.text((x - 30, H - pad + 14), f"{xu*M_PER_U:.0f}m", font=font(18), fill=(200, 205, 215))
    for j in range(0, 7):
        zu = zmin + (zmax - zmin) * j / 6
        _, y = px(0, zu)
        d.line([(pad - 8, y), (pad, y)], fill=(180, 185, 195), width=2)
        d.text((pad - 90, y - 10), f"{zu*M_PER_U:.1f}m", font=font(18), fill=(200, 205, 215))

    d.text((pad, 30), "Z 高度剖面（沿主路径）", font=font(40, True), fill=(255, 255, 255))
    d.text((pad, 86), "横轴：累计行走距离 / m　纵轴：海拔 z / m　台阶=NAV 区中心高度", font=font(22), fill=(200, 205, 215))

    out = OUT_DIR / "r518_profile.png"
    img.save(out)
    return out, xs[-1]


# ---------------------------------------------------------------------------
# 图3：NAV 密度热力（栅格化区数）
# ---------------------------------------------------------------------------
def draw_nav_heat(areas, tr):
    """把地图按固定栅格统计每格 NAV 区数，蓝→红热力，标最高/最低聚集。"""
    W, H = LONG_EDGE, int(LONG_EDGE * 0.82)
    cell = 256.0  # 栅格边长 u（≈6.5m）
    # 用世界包围盒对齐栅格
    (xmin, ymin, xmax, ymax) = (tr.xmin, tr.ymin, tr.xmax, tr.ymax)
    cols = max(1, math.ceil((xmax - xmin) / cell))
    rows = max(1, math.ceil((ymax - ymin) / cell))
    grid = [[0] * cols for _ in range(rows)]
    for a in areas:
        cx, cy = a["center"][0], a["center"][1]
        c = int((cx - xmin) / cell)
        r = int((ymax - cy) / cell)  # 北在上
        if 0 <= c < cols and 0 <= r < rows:
            grid[r][c] += 1

    img = Image.new("RGB", (W, H), (24, 26, 30))
    d = ImageDraw.Draw(img)
    vmax = max(max(r) for r in grid) or 1

    def heat(v):
        """0→深蓝，vmax→亮红。"""
        t = v / vmax
        return (int(40 + 200 * t), int(80 - 60 * t), int(180 - 160 * t))

    pad = 90
    gx0, gy0 = pad, pad + 40
    cw = (W - 2 * pad) / cols
    ch = (H - 2 * pad - 60) / rows
    for r in range(rows):
        for c in range(cols):
            v = grid[r][c]
            x0 = gx0 + c * cw
            y0 = gy0 + r * ch
            color = heat(v) if v > 0 else (38, 40, 46)
            d.rectangle([x0, y0, x0 + cw, y0 + ch], fill=color, outline=(20, 22, 26), width=1)

    # 找最高/最低（>0）聚集格
    best_hi = best_lo = None
    for r in range(rows):
        for c in range(cols):
            v = grid[r][c]
            if v == 0:
                continue
            if best_hi is None or v > best_hi[0]:
                best_hi = (v, c, r)
            if best_lo is None or v < best_lo[0]:
                best_lo = (v, c, r)
    for tag, b, col in [("最高聚集", best_hi, (255, 90, 90)), ("最低聚集", best_lo, (120, 180, 255))]:
        if b:
            v, c, r = b
            cx = gx0 + (c + 0.5) * cw
            cy = gy0 + (r + 0.5) * ch
            d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], outline=col, width=3)
            d.text((cx + 20, cy - 12), f"{tag} {v}区", font=font(24, True), fill=col)

    d.text((pad, 30), "NAV 密度热力（每格 NAV 区数）", font=font(40, True), fill=(255, 255, 255))
    # 【裁定34】显示栅格边长 cell=256u 为绘图内参，判据/数据源无此字段，
    # 图注不写 256u/6.5m 数字，只保留疏密色义。
    d.text((pad, 86), "蓝=稀疏　红=密集（每格 NAV 区数）",
           font=font(22), fill=(200, 205, 215))
    out = OUT_DIR / "r518_navheat.png"
    img.save(out)
    return out, vmax


# ---------------------------------------------------------------------------
# 图4：材质分区（texinfo 归类 + 中文图例）
# ---------------------------------------------------------------------------
# 材质 → 中文类别与颜色（按本图实测材质表归纳）
MATERIAL_GROUPS = [
    (("concrete/concrete_floor_01",), "可走台地/室内地面", (90, 170, 110)),
    (("concrete/cinderwall02",), "陡壁/侧墙（cinderwall）", (150, 96, 84)),
    (("maps/r517_takeover_a/concrete/blend_sidewalk_01_wvt_patch",), "铺装路面（人行道 WVT）", (150, 158, 170)),
    (("concrete/blacktop_ext_04", "concrete/blacktop_ext_02"), "沥青路面", (96, 100, 108)),
    (("coord2map/facade_office_night", "coord2map/facade_concrete", "coord2map/facade_brick_night"), "建筑立面", (176, 132, 96)),
    (("metal/metalwall003a",), "金属墙板", (150, 150, 160)),
    (("glass/urban_glass_03", "coord2map/window_glass", "coord2map/facade_glass_night"), "玻璃/幕墙", (110, 160, 200)),
    (("coord2map/window_lit",), "亮窗", (240, 210, 120)),
    (("coord2map/shopfront",), "商铺门面", (190, 140, 170)),
    (("tile/urban_tilewall01a", "tile/yellow02"), "瓷砖/面砖", (170, 160, 120)),
    (("concrete/street_overlay_parkingstripe", "concrete/roadcrosswalk_overlay"), "道路标线", (230, 226, 160)),
    (("tools/toolsskybox", "tools/toolstrigger"), "逻辑/天幕（不计入）", (70, 70, 76)),
]


def material_category(mat: str):
    """材质名 → (类别名, 颜色)；未归类进『其他』。"""
    m = mat.casefold()
    for keys, label, color in MATERIAL_GROUPS:
        if m in [k.casefold() for k in keys]:
            return label, color
    return "其他", (130, 130, 130)


def draw_materials(faces, tr):
    """按材质类别把面投影到顶视上色，中文图例。"""
    W, H = LONG_EDGE, int(LONG_EDGE * 0.82)
    pad = 90
    img = Image.new("RGB", (W, H), (24, 26, 30))
    d = ImageDraw.Draw(img)

    cat_counts = {}
    # 按类别分图层，避免后画覆盖先画
    for keys, label, color in MATERIAL_GROUPS:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        n = 0
        for f in faces:
            mat = (f.texinfo.mat or "").casefold()
            cat, _ = material_category(mat)
            if cat != label:
                continue
            poly = [tr.px(edge.a[0], edge.a[1]) for edge in f.edges]
            if len(poly) >= 3:
                ld.polygon(poly, fill=color + (150,))
                n += 1
        cat_counts[label] = n
        img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"), (0, 0))
        d = ImageDraw.Draw(img)

    d.text((pad, 30), "材质分区（按 texinfo 材质归类）", font=font(40, True), fill=(255, 255, 255))
    d.text((pad, 86), "顶视正交投影；颜色对应右侧中文图例", font=font(22), fill=(200, 205, 215))

    # 右侧图例
    lx, ly = W - 560, pad + 60
    for keys, label, color in MATERIAL_GROUPS:
        n = cat_counts.get(label, 0)
        d.rectangle([lx, ly, lx + 26, ly + 18], fill=color, outline=(255, 255, 255), width=1)
        d.text((lx + 38, ly - 2), f"{label}（{n}面）", font=font(20), fill=(225, 228, 235))
        ly += 38

    out = OUT_DIR / "r518_materials.png"
    img.save(out)
    return out, cat_counts


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main():
    # 【裁定34】唯一判据源：先读 criteria.json，图注口径词与文件对齐；本观察脚本不做门限判定，
    # 不自行写死 95% / 50.18–79.59% / 22m / 0.1%–5% 等门限（那些归 vbsp/navgen 流程）。
    criteria = load_criteria()
    l1_text = (criteria.get("观察套件", {}) or {}).get("L1口径", "")
    for term in ("NAV 口径", "几何可走面图"):
        if term not in l1_text:
            print(f"[警告] 判据文件 L1口径 未含口径词「{term}」，请人工核对")

    areas = load_nav()
    bsp, ents, faces = load_bsp()
    adj, index_of = build_adjacency(areas)

    # 出生点实体
    spawn = find_entity(ents, "info_player_start")
    # 终点/救援：info_survivor_rescue 三点簇
    rescue_pts = []
    for e in ents:
        if e["classname"] == "info_survivor_rescue":
            p = e["origin"].split()
            rescue_pts.append([float(p[0]), float(p[1]), float(p[2])])

    # 带几何第二口径（水/林/崖/建筑体量半透明叠加）；缺失则兜底
    bands, size_u, box_ox, box_oy = load_bands()
    band_unwalk_pct = None
    if BANDS_JSON.exists():
        band_unwalk_pct = json.loads(BANDS_JSON.read_text(encoding="utf-8")).get(
            "seed0", {}).get("unwalkPct")

    # 主路径必须落在最大连通块（主图）内：出生点实体可能落在孤立小岛上，
    # 直接取最近区会得到 8 区孤岛、BFS 不通；因此先定位主块，再在主块内取近端/终点。
    main_set = largest_component(areas, adj, index_of)
    spawn_pt = (spawn[0], spawn[1]) if spawn else (0, 0)
    rescue_cx = sum(p[0] for p in rescue_pts) / len(rescue_pts) if rescue_pts else 0
    rescue_cy = sum(p[1] for p in rescue_pts) / len(rescue_pts) if rescue_pts else 0
    # 主块内离出生点最近的区作路径起点，主块内离救援簇最近的区作终点
    spawn_area, _ = nearest_in_set(areas, spawn_pt, main_set)
    goal_area, _ = nearest_in_set(areas, (rescue_cx, rescue_cy), main_set)
    path_chain = bfs_path(areas, adj, index_of, spawn_area["id"], goal_area["id"])

    # 出生点实体真正落在哪个区（可能是未接通孤岛），单独圈出，不许画成已连通
    island_seed = None
    island_set = set()
    if spawn:
        near_all, _ = nearest_area(areas, spawn_pt)
        if near_all is not None:
            island_seed = near_all["id"]
            island_set = component_containing(areas, adj, index_of, island_seed)
            # 若实体最近区其实就在主块内，则不算孤岛（避免误圈）
            if island_set <= main_set:
                island_set = set()
                island_seed = None

    # 图1 平面图（L1 单一口径 NAV；同时返回变换，供其它图共用口径）
    bounds = world_bounds(areas, ents, faces)
    tr = Transform(bounds, LONG_EDGE, int(LONG_EDGE * 0.82), 90)
    fp_out, _, walk_ratio = draw_floorplan(
        areas, adj, index_of, ents, faces, path_chain, spawn, rescue_pts,
        island_set=island_set, island_seed_id=island_seed)
    # 图1b 几何可走面图（带几何口径，独立成图，不与 NAV 混用）
    geom_out, geom_ratio = draw_geometric(bands, size_u, box_ox, box_oy)
    # 图2 剖面
    prof_out, path_u = draw_profile(path_chain, tr)
    # 图3 热力
    heat_out, vmax = draw_nav_heat(areas, tr)
    # 图4 材质
    mat_out, cat_counts = draw_materials(faces, tr)

    # 主路径统计
    path_m = (path_u or 0) * M_PER_U
    report = {
        "bsp": str(BSP_PATH),
        "nav": str(NAV_PATH),
        "spawn_entity": spawn,
        "spawn_nav_area": spawn_area["id"] if spawn_area else None,
        "goal_nav_area": goal_area["id"] if goal_area else None,
        "rescue_pts": rescue_pts,
        "path_areas": len(path_chain) if path_chain else 0,
        "path_length_u": round(path_u or 0, 1),
        "path_length_m": round(path_m, 2),
        "nav_areas_total": len(areas),
        "nav_components_max_density_cell": vmax,
        "walk_grid_ratio": walk_ratio,
        "geometry_band_ratio": geom_ratio,
        "spawn_island": {
            "seed_area": island_seed,
            "area_count": len(island_set),
            "connected_to_main": not bool(island_set),
        },
        "material_face_counts": cat_counts,
        "outputs": {
            "floorplan": str(fp_out),
            "walkgeom": str(geom_out),
            "profile": str(prof_out),
            "navheat": str(heat_out),
            "materials": str(mat_out),
        },
    }
    (OUT_DIR / "r518_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
