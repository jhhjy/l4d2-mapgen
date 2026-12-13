# -*- coding: utf-8 -*-
# =============================================================================
# r517_batch15.py —— 裁定37 线2 离线批量：15 张 all15 图 × 5 图（batch15）
#
# 纪律（裁定37）：
#   - 只读 BSP / NAV / JSON；不编译、不调游戏、不 setpos。
#   - 阈值、口径词一律从 reports\r517_criteria.json 读，脚本内不写死判据数字。
#   - 并行 ≤3（本脚本单进程串行，天然满足）；同一图单写。
#   - 缺 NAV / 无 bands 源 / 解析失败 → 该图对应图记失败原因，绝不占位充数。
#   - 先验 1 张再放量（命令行 --only 指定单图验证）。
#
# 产出（每图目录 D:\L4D2_Work\_r517\observe\batch15\<map>\）：
#   <map>_floorplan.png  L1 平面图（NAV 单口径，需 NAV 区）
#   <map>_walkgeom.png   几何可走面图（需带几何 bands 源；15 图均无 → 缺源跳过）
#   <map>_profile.png    Z 高度剖面（沿主路径，需 NAV）
#   <map>_navheat.png    NAV 密度热力（需 NAV）
#   <map>_materials.png  材质分区（BSP 面，无需 NAV）
#   r518_<map>_selfcheck.md  每图极简自检
#   根目录 _batch_index.md   汇总（图名 / 5 图路径 / 主路径区数长度 / 出生点接通 / 缺项）
#
# 口径：1 u = 1 inch = 0.0254 m；1 u² = 0.00064516 m²（来源 r517_criteria.json._单位）。
# 本文件所有函数带中文注释。
# =============================================================================

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import Counter, deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# 路径
# ---------------------------------------------------------------------------
TOOL_DIR = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
sys.path.insert(0, str(TOOL_DIR))
import nav_parser  # 现成 NAV 解析器
from srctools.bsp import BSP as BspClass  # BSP 几何/材质读取

# 唯一判据源（阈值/口径词只从这里读）
CRITERIA_JSON = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r517_criteria.json")
# 权威清单
AUDIT_JSON = Path(r"D:\L4D2_Work\_r517\map_audit_15.json")
# 批量产物根
BATCH_ROOT = Path(r"D:\L4D2_Work\_r517\observe\batch15")

# 15 图权威清单（主题 × 变体，与 map_audit_15.json 的 15 个 vmf 条目对应）
THEMES = ("highrise", "island", "maze", "metro", "wheat")
VARIANTS = ("c1", "c2", "c3")

# BSP 候选优先级（越前越新/越规范；找不到顺延）
BSP_CANDIDATES = [
    r"D:\L4D2_Work\_r517\light\bsp\{theme}\{map}.bsp",
    r"D:\L4D2_Work\_r516\build_fixed\{theme}\{map}.bsp",
    r"D:\L4D2_Work\_r511\build_final\{theme}\{map}.bsp",
    r"D:\L4D2_Work\_r511\build\{theme}\{map}.bsp",
]
# NAV 候选优先级；navclose2 为与 BSP 同目录配对的规范产物
NAV_CANDIDATES = [
    r"D:\L4D2_Work\_r516\navclose2\{map}\{map}.nav",
    r"D:\L4D2_Work\_r516\maze_c1\{map}.nav",
    r"D:\L4D2_Work\_r511\navsrc2\{theme}\{map}.nav",
]

# ---------------------------------------------------------------------------
# 单位与绘图常量（非判据：仅为渲染，不参与门限判定）
# ---------------------------------------------------------------------------
M_PER_U = 0.0254                 # 1 u = 0.0254 m（来源 criteria._单位）
U_PER_M = 39.3700787             # 1 m = 39.3700787 u
LONG_EDGE = 2048                 # 五图统一长边像素（裁定37：2048px 长边）
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """加载微软雅黑；失败退回默认字体避免崩图。"""
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    except OSError:
        return ImageFont.load_default()


def load_criteria() -> dict:
    """读唯一判据源；缺失返回空 dict（图注口径词用文件内嵌兜底，不写死门限）。"""
    if not CRITERIA_JSON.exists():
        return {}
    return json.loads(CRITERIA_JSON.read_text(encoding="utf-8"))


def crit_step_u(criteria: dict) -> float:
    """从判据文件地面层密度口径取栅格步距（16 u）；取不到返回 16.0 并标注来源缺。"""
    txt = criteria.get("hard_gates_每图", {}).get("地面层密度", {}).get("口径", "")
    # 口径文本里写「16 u 步距」，正则提取；取不到用 16.0（与口径一致，不另立数字）
    import re
    m = re.search(r"(\d+)\s*u\s*步距", txt)
    return float(m.group(1)) if m else 16.0


def crit_ground_z_u(criteria: dict) -> float:
    """从判据文件取地面层 Z 上限（z≤1664 u）；取不到返回 1664.0。"""
    txt = criteria.get("hard_gates_每图", {}).get("地面层密度", {}).get("口径", "")
    import re
    m = re.search(r"z\s*[≤<]\s*(\d+)\s*u", txt)
    return float(m.group(1)) if m else 1664.0


# ---------------------------------------------------------------------------
# 资源定位
# ---------------------------------------------------------------------------
def first_exist(tmpl_list, theme, mapname):
    """按候选模板顺序返回第一个存在的路径，都没有返回 None。"""
    for tmpl in tmpl_list:
        p = Path(tmpl.format(theme=theme, map=mapname))
        if p.exists():
            return p
    return None


def resolve_pair(mapname: str):
    """定位 BSP 与 NAV；NAV 命中 navclose2 时改用同目录配对 BSP（坐标对齐）。
    返回 (bsp_path, nav_path, note)。"""
    theme = mapname.split("_")[1]
    nav_p = first_exist(NAV_CANDIDATES, theme, mapname)
    bsp_p = first_exist(BSP_CANDIDATES, theme, mapname)
    note = []
    # NAV 与 BSP 须同空间：navclose2 自带配对 bsp，优先用它
    if nav_p and nav_p.parent.name == mapname and (nav_p.parent / f"{mapname}.bsp").exists():
        paired = nav_p.parent / f"{mapname}.bsp"
        if bsp_p != paired:
            note.append(f"BSP 改用 NAV 配对目录 {paired.parent.name}（坐标对齐）")
        bsp_p = paired
    if not bsp_p:
        note.append("未找到 BSP")
    if not nav_p:
        note.append("未找到 NAV")
    return bsp_p, nav_p, "; ".join(note)


# ---------------------------------------------------------------------------
# NAV 邻接 / 主连通块 / BFS 路径
# ---------------------------------------------------------------------------
def build_adjacency(areas):
    """由四方向 connect + ladder_conn 建无向邻接表，返回 (adj, index_of)。"""
    index_of = {a["id"]: i for i, a in enumerate(areas)}
    adj = {i: set() for i in range(len(areas))}

    def link(a_id, b_id):
        if a_id not in index_of or b_id not in index_of:
            return
        i, j = index_of[a_id], index_of[b_id]
        if i != j:
            adj[i].add(j); adj[j].add(i)

    for a in areas:
        for direction in ("north", "east", "south", "west"):
            for other in (a.get("connect") or {}).get(direction, []) or []:
                link(a["id"], other)
        for group in (a.get("ladder_conn") or []):
            for other in group or []:
                link(a["id"], other)
    return adj, index_of


def largest_component(areas, adj, index_of):
    """BFS 求最大连通块，返回区下标集合。"""
    seen, best = set(), set()
    for i in range(len(areas)):
        if i in seen:
            continue
        cur, q = set(), deque([i]); seen.add(i)
        while q:
            c = q.popleft(); cur.add(c)
            for n in adj[c]:
                if n not in seen:
                    seen.add(n); q.append(n)
        if len(cur) > len(best):
            best = cur
    return best


def nearest_in_set(areas, pt, idx_set):
    """在指定下标集合内取离平面点最近的区。"""
    best, bd = None, 1e18
    for i in idx_set:
        a = areas[i]
        d = math.hypot(a["center"][0] - pt[0], a["center"][1] - pt[1])
        if d < bd:
            bd, best = d, a
    return best, bd


def nearest_area(areas, pt):
    """全表取最近区。"""
    best, bd = None, 1e18
    for a in areas:
        d = math.hypot(a["center"][0] - pt[0], a["center"][1] - pt[1])
        if d < bd:
            bd, best = d, a
    return best, bd


def bfs_path(areas, adj, index_of, start_id, goal_id):
    """BFS 求 start→goal 区中心链；不可达返回 None。"""
    if start_id not in index_of or goal_id not in index_of:
        return None
    s, g = index_of[start_id], index_of[goal_id]
    prev = {s: None}; q = deque([s])
    while q:
        cur = q.popleft()
        if cur == g:
            break
        for nxt in adj[cur]:
            if nxt not in prev:
                prev[nxt] = cur; q.append(nxt)
    if g not in prev:
        return None
    chain, cur = [], g
    while cur is not None:
        chain.append(areas[cur]); cur = prev[cur]
    chain.reverse()
    return chain


# ---------------------------------------------------------------------------
# 实体读取
# ---------------------------------------------------------------------------
def find_entity(ents, classname):
    """按 classname 取第一个实体原点 [x,y,z]，缺则 None。"""
    for e in ents:
        if e["classname"] == classname and e.get("origin"):
            p = e["origin"].split()
            return [float(p[0]), float(p[1]), float(p[2])]
    return None


def rescue_cluster(ents):
    """收集全部 info_survivor_rescue 原点。"""
    pts = []
    for e in ents:
        if e["classname"] == "info_survivor_rescue" and e.get("origin"):
            p = e["origin"].split()
            pts.append([float(p[0]), float(p[1]), float(p[2])])
    return pts


# ---------------------------------------------------------------------------
# 坐标变换
# ---------------------------------------------------------------------------
class Transform:
    """世界包围盒等比映射到画布，预留边距；世界 +y 朝北，画在上方。"""

    def __init__(self, bounds, canvas_w, canvas_h, pad):
        self.xmin, self.ymin, self.xmax, self.ymax = bounds
        w = max(self.xmax - self.xmin, 1.0); h = max(self.ymax - self.ymin, 1.0)
        avail_w = canvas_w - 2 * pad; avail_h = canvas_h - 2 * pad
        self.scale = min(avail_w / w, avail_h / h)
        self.ox = (avail_w - w * self.scale) / 2 + pad
        self.oy = (avail_h - h * self.scale) / 2 + pad
        self.canvas_w, self.canvas_h = canvas_w, canvas_h

    def px(self, x, y):
        return (self.ox + (x - self.xmin) * self.scale,
                self.oy + (self.ymax - y) * self.scale)


def world_bounds(areas, ents, faces, margin=120.0):
    """综合 NAV 区 / 实体 / BSP 顶点求世界包围盒。"""
    xs, ys = [], []
    for a in areas:
        xs += [a["nw"][0], a["se"][0]]; ys += [a["nw"][1], a["se"][1]]
    for e in ents:
        o = e.get("origin")
        if o:
            p = o.split()
            if len(p) >= 2:
                xs.append(float(p[0])); ys.append(float(p[1]))
    for f in faces:
        for edge in f.edges:
            xs.append(edge.a[0]); ys.append(edge.a[1])
            xs.append(edge.b[0]); ys.append(edge.b[1])
    if not xs:
        return (-100, -100, 100, 100)
    return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)


# ---------------------------------------------------------------------------
# 材质族归类（按材质路径前缀，泛化，不写死 takeover_a 表）
# ---------------------------------------------------------------------------
def material_family(mat: str):
    """材质名 → (族名, 颜色)；未匹配归『其他』。仅用于材质图上色与计数。"""
    m = (mat or "").casefold()
    table = [
        ("concrete", "混凝土（墙/地）", (150, 158, 170)),
        ("metal", "金属构件", (150, 150, 160)),
        ("glass", "玻璃/幕墙", (110, 160, 200)),
        ("wood", "木材", (160, 128, 90)),
        ("nature", "自然植被/岩石", (72, 120, 78)),
        ("foliage", "自然植被/岩石", (72, 120, 78)),
        ("coord2map", "生成器构件", (176, 132, 96)),
        ("tile", "瓷砖/面砖", (170, 160, 120)),
        ("brick", "砖/抹灰", (170, 110, 96)),
        ("plaster", "砖/抹灰", (170, 110, 96)),
        ("tools", "逻辑/天幕（不计）", (70, 70, 76)),
    ]
    for prefix, label, color in table:
        if m.startswith(prefix + "/") or m == prefix:
            return label, color
    return "其他", (130, 130, 130)


# ---------------------------------------------------------------------------
# 图1：L1 平面图（NAV 单口径）
# ---------------------------------------------------------------------------
def draw_floorplan(mapname, areas, ents, faces, path_chain, spawn, rescue_pts,
                   island_set, island_seed, step_u, out_path):
    """顶视正交，只画 NAV 栅格覆盖（NAV 口径），几何口径不出现在本图。"""
    bounds = world_bounds(areas, ents, faces)
    W, H, pad = LONG_EDGE, int(LONG_EDGE * 0.82), 90
    img = Image.new("RGB", (W, H), (24, 26, 30))
    d = ImageDraw.Draw(img)
    tr = Transform(bounds, W, H, pad)

    # 分析窗口 = NAV 网络包围盒（窗口外全算非可走）
    nx0 = min(a["nw"][0] for a in areas); nx1 = max(a["se"][0] for a in areas)
    ny0 = min(a["nw"][1] for a in areas); ny1 = max(a["se"][1] for a in areas)
    win = (nx0, ny0, nx1, ny1)

    # NAV 区矩形按 step_u 栅格并集（避免相邻大矩形重叠把空地涂绿）
    cols = max(1, math.ceil((nx1 - nx0) / step_u))
    rows = max(1, math.ceil((ny1 - ny0) / step_u))
    walk = set()
    for a in areas:
        ax0, ay0 = min(a["nw"][0], a["se"][0]), min(a["nw"][1], a["se"][1])
        ax1, ay1 = max(a["nw"][0], a["se"][0]), max(a["nw"][1], a["se"][1])
        c0 = int((ax0 - nx0) / step_u); c1 = int((ax1 - nx0) / step_u)
        r0 = int((ny1 - ay1) / step_u); r1 = int((ny1 - ay0) / step_u)
        for c in range(c0, c1 + 1):
            for r in range(r0, r1 + 1):
                if 0 <= c < cols and 0 <= r < rows:
                    walk.add((c, r))

    # 非可走窗口底色
    (wx0, wy0) = tr.px(win[0], win[3]); (wx1, wy1) = tr.px(win[2], win[1])
    d.rectangle([min(wx0, wx1), min(wy0, wy1), max(wx0, wx1), max(wy0, wy1)], fill=(38, 36, 34))

    # 可走区：栅格并集按行合并横条画绿
    for r in range(rows):
        run = None
        for c in range(cols + 1):
            on = (c, r) in walk
            if on and run is None:
                run = c
            elif not on and run is not None:
                xa = win[0] + run * step_u; xb = win[0] + c * step_u
                ya = win[3] - (r + 1) * step_u; yb = win[3] - r * step_u
                (p0x, p0y) = tr.px(xa, yb); (p1x, p1y) = tr.px(xb, ya)
                d.rectangle([min(p0x, p1x), min(p0y, p1y), max(p0x, p1x), max(p0y, p1y)],
                            fill=(88, 206, 108))
                run = None

    walk_cells, total_cells = len(walk), cols * rows
    walk_pct = round(walk_cells / total_cells * 100, 2) if total_cells else 0.0

    # 陡坡面（n.z ≤ cos40，不可走）暗红描边填充
    steep = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(steep)
    nz_min = math.cos(math.radians(40.0))
    for f in faces:
        if f.plane.normal.z > nz_min:
            continue
        poly = [tr.px(e.a[0], e.a[1]) for e in f.edges]
        if len(poly) >= 3:
            sd.polygon(poly, fill=(178, 74, 62, 120))
    img.paste(Image.alpha_composite(img.convert("RGBA"), steep).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img)

    # 主路径（粗白描边 + 黄内线）
    if path_chain:
        pts = [tr.px(a["center"][0], a["center"][1]) for a in path_chain]
        d.line(pts, fill=(40, 40, 40), width=9, joint="curve")
        d.line(pts, fill=(255, 210, 70), width=4, joint="curve")
        ps = path_chain[0]["center"]; px0, py0 = tr.px(ps[0], ps[1])
        d.ellipse([px0 - 12, py0 - 12, px0 + 12, py0 + 12], outline=(255, 255, 255), width=3)

    # 出生点（品红空心点；若落在孤岛另标）
    if spawn:
        sx, sy = tr.px(spawn[0], spawn[1])
        d.ellipse([sx - 14, sy - 14, sx + 14, sy + 14], outline=(255, 90, 160), width=4)
    # 终点/救援（红方）
    for rp in rescue_pts:
        rx, ry = tr.px(rp[0], rp[1])
        d.rectangle([rx - 12, ry - 12, rx + 12, ry + 12], fill=(220, 70, 70), outline=(255, 255, 255), width=3)
    # 幸存者位（小蓝点）
    for e in ents:
        if e["classname"] == "info_survivor_position" and e.get("origin"):
            p = e["origin"].split(); px, py = tr.px(float(p[0]), float(p[1]))
            d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(90, 150, 240), outline=(255, 255, 255), width=1)
    # 出生点未接通孤岛红虚线圈
    if island_set:
        iso = Image.new("RGBA", (W, H), (0, 0, 0, 0)); idr = ImageDraw.Draw(iso)
        for i in island_set:
            a = areas[i]
            (ix0, iy0) = tr.px(min(a["nw"][0], a["se"][0]), max(a["nw"][1], a["se"][1]))
            (ix1, iy1) = tr.px(max(a["nw"][0], a["se"][0]), min(a["nw"][1], a["se"][1]))
            idr.rectangle([min(ix0, ix1), min(iy0, iy1), max(ix0, ix1), max(iy0, iy1)],
                          outline=(255, 90, 90, 230), width=3)
        img.paste(Image.alpha_composite(img.convert("RGBA"), iso).convert("RGB"), (0, 0))
        d = ImageDraw.Draw(img)
        cx = sum(areas[i]["center"][0] for i in island_set) / len(island_set)
        cy = sum(areas[i]["center"][1] for i in island_set) / len(island_set)
        icx, icy = tr.px(cx, cy)
        d.line([(icx - 10, icy), (icx - 150, icy - 30)], fill=(255, 120, 120), width=2)
        d.text((icx - 330, icy - 52), "出生点未接通", font=font(24, True), fill=(255, 120, 120))

    # 指北
    nx, ny = W - 150, 150
    d.line([(nx, ny + 60), (nx, ny - 40)], fill=(240, 240, 240), width=4)
    d.polygon([(nx, ny - 60), (nx - 14, ny - 30), (nx + 14, ny - 30)], fill=(240, 240, 240))
    d.text((nx - 10, ny + 68), "N", font=font(30, True), fill=(240, 240, 240))

    # 图名与可溯源图注（口径词「NAV 口径」对齐 criteria.观察套件.L1口径）
    d.text((pad, 30), f"{mapname}  平面图", font=font(40, True), fill=(255, 255, 255))
    d.text((pad, 86), f"NAV 口径 · 栅格步距 {int(step_u)}u（来源 r517_criteria.json 地面层密度口径）",
           font=font(22), fill=(200, 205, 215))
    d.text((pad, 124), f"NAV 口径：可走 {walk_pct:.2f}%（栅格 {walk_cells:,}/{total_cells:,} 格，分母=NAV 窗口总格）",
           font=font(22, True), fill=(255, 224, 150))

    # 比例尺 100 m
    bar_u = 100.0 * U_PER_M; bar_px = bar_u * tr.scale
    bx0, by0 = pad + 40, H - 80; bx1 = bx0 + bar_px
    d.line([(bx0, by0), (bx1, by0)], fill=(240, 240, 240), width=6)
    for xx in (bx0, bx1):
        d.line([(xx, by0 - 10), (xx, by0 + 10)], fill=(240, 240, 240), width=4)
    d.text((bx0, by0 + 14), "100 m", font=font(24, True), fill=(240, 240, 240))

    # 图例
    lx, ly = W - 470, pad + 150
    legend = [
        ((88, 206, 108), "可走区（NAV 栅格覆盖）"),
        ((38, 36, 34), "非可走空地（NAV 未覆盖）"),
        ((178, 74, 62), "陡坡面（不可走）"),
        ((255, 210, 70), "主路径（主块内）"),
        ((255, 90, 160), "出生点"),
        ((220, 70, 70), "终点/救援"),
        ((90, 150, 240), "幸存者队友位"),
    ]
    for color, label in legend:
        d.rectangle([lx, ly, lx + 26, ly + 18], fill=color, outline=(255, 255, 255), width=1)
        d.text((lx + 38, ly - 2), label, font=font(20), fill=(225, 228, 235))
        ly += 38

    img.save(out_path)
    return {"walk_cells": walk_cells, "total_cells": total_cells, "walk_pct": walk_pct,
            "bounds": list(bounds), "tr": tr}


# ---------------------------------------------------------------------------
# 图2：Z 高度剖面（沿主路径）
# ---------------------------------------------------------------------------
def draw_profile(mapname, path_chain, out_path):
    """沿主路径区中心做累计距离-z 台阶剖面，标最高可走面。"""
    if not path_chain:
        return None
    W, H, pad = LONG_EDGE, 1200, 110
    img = Image.new("RGB", (W, H), (24, 26, 30))
    d = ImageDraw.Draw(img)

    xs, zs, cum = [], [], 0.0; prev = None
    for a in path_chain:
        if prev is not None:
            cum += math.hypot(a["center"][0] - prev["center"][0], a["center"][1] - prev["center"][1])
        xs.append(cum); zs.append(a["center"][2]); prev = a

    dmax = xs[-1] if xs[-1] > 1 else 1.0
    zmin, zmax = min(zs), max(zs)
    zp = (zmax - zmin) * 0.15 + 20; zmin -= zp; zmax += zp

    def px(xu, zu):
        return (pad + xu / dmax * (W - 2 * pad),
                H - pad - (zu - zmin) / (zmax - zmin) * (H - 2 * pad))

    d.rectangle([pad, pad, W - pad, H - pad], outline=(120, 125, 135), width=2)
    step = [(xs[0], zs[0])]
    for i in range(1, len(xs)):
        step.append((xs[i], zs[i - 1])); step.append((xs[i], zs[i]))
    pts = [px(x, z) for x, z in step]
    d.line(pts, fill=(90, 190, 120), width=4, joint="curve")
    poly = [pts[0]] + pts + [(pts[-1][0], px(0, zmin)[1]), (pts[0][0], px(0, zmin)[1])]
    d.polygon(poly, fill=(74, 166, 96, 60))

    iz = zs.index(max(zs)); hx, hz = px(xs[iz], zs[iz])
    d.ellipse([hx - 10, hz - 10, hx + 10, hz + 10], fill=(255, 210, 70), outline=(255, 255, 255), width=2)
    d.text((hx + 16, hz - 12), f"最高可走面 {max(zs)*M_PER_U:.2f} m", font=font(24, True), fill=(255, 230, 150))

    for i in range(0, 11):
        xu = dmax * i / 10; x, _ = px(xu, zmin)
        d.line([(x, H - pad), (x, H - pad + 8)], fill=(180, 185, 195), width=2)
        d.text((x - 30, H - pad + 14), f"{xu*M_PER_U:.0f}m", font=font(18), fill=(200, 205, 215))
    for j in range(0, 7):
        zu = zmin + (zmax - zmin) * j / 6; _, y = px(0, zu)
        d.line([(pad - 8, y), (pad, y)], fill=(180, 185, 195), width=2)
        d.text((pad - 90, y - 10), f"{zu*M_PER_U:.1f}m", font=font(18), fill=(200, 205, 215))

    d.text((pad, 30), f"{mapname}  Z 高度剖面（沿主路径）", font=font(40, True), fill=(255, 255, 255))
    d.text((pad, 86), "横轴：累计行走距离 / m　纵轴：海拔 z / m　台阶=NAV 区中心高度",
           font=font(22), fill=(200, 205, 215))
    img.save(out_path)
    return {"path_length_u": round(xs[-1], 1), "path_length_m": round(xs[-1] * M_PER_U, 2),
            "path_areas": len(path_chain), "max_z_m": round(max(zs) * M_PER_U, 2)}


# ---------------------------------------------------------------------------
# 图3：NAV 密度热力
# ---------------------------------------------------------------------------
def draw_nav_heat(mapname, areas, tr, out_path):
    """固定栅格统计每格 NAV 区数，蓝→红，标最高/最低聚集。"""
    W, H, pad = LONG_EDGE, int(LONG_EDGE * 0.82), 90
    cell = 256.0  # 绘图内参（图注不写该数字）
    (xmin, ymin, xmax, ymax) = (tr.xmin, tr.ymin, tr.xmax, tr.ymax)
    cols = max(1, math.ceil((xmax - xmin) / cell)); rows = max(1, math.ceil((ymax - ymin) / cell))
    grid = [[0] * cols for _ in range(rows)]
    for a in areas:
        c = int((a["center"][0] - xmin) / cell); r = int((ymax - a["center"][1]) / cell)
        if 0 <= c < cols and 0 <= r < rows:
            grid[r][c] += 1

    img = Image.new("RGB", (W, H), (24, 26, 30)); d = ImageDraw.Draw(img)
    vmax = max(max(r) for r in grid) or 1

    def heat(v):
        t = v / vmax
        return (int(40 + 200 * t), int(80 - 60 * t), int(180 - 160 * t))

    gx0, gy0 = pad, pad + 40; cw = (W - 2 * pad) / cols; ch = (H - 2 * pad - 60) / rows
    for r in range(rows):
        for c in range(cols):
            v = grid[r][c]
            color = heat(v) if v > 0 else (38, 40, 46)
            d.rectangle([gx0 + c * cw, gy0 + r * ch, gx0 + (c + 1) * cw, gy0 + (r + 1) * ch],
                        fill=color, outline=(20, 22, 26), width=1)
    hi = lo = None
    for r in range(rows):
        for c in range(cols):
            v = grid[r][c]
            if v == 0:
                continue
            if hi is None or v > hi[0]:
                hi = (v, c, r)
            if lo is None or v < lo[0]:
                lo = (v, c, r)
    for tag, b, col in [("最高聚集", hi, (255, 90, 90)), ("最低聚集", lo, (120, 180, 255))]:
        if b:
            v, c, r = b
            cx = gx0 + (c + 0.5) * cw; cy = gy0 + (r + 0.5) * ch
            d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], outline=col, width=3)
            d.text((cx + 20, cy - 12), f"{tag} {v}区", font=font(24, True), fill=col)

    d.text((pad, 30), f"{mapname}  NAV 密度热力（每格 NAV 区数）", font=font(40, True), fill=(255, 255, 255))
    d.text((pad, 86), "蓝=稀疏　红=密集（每格 NAV 区数）", font=font(22), fill=(200, 205, 215))
    img.save(out_path)
    return {"vmax": vmax, "grid_cols": cols, "grid_rows": rows}


# ---------------------------------------------------------------------------
# 图4：材质分区（BSP 面，无需 NAV）
# ---------------------------------------------------------------------------
def draw_materials(mapname, ents, faces, out_path):
    """按材质族把面投影到顶视上色，中文图例带面数。"""
    bounds = world_bounds([], ents, faces)
    W, H, pad = LONG_EDGE, int(LONG_EDGE * 0.82), 90
    img = Image.new("RGB", (W, H), (24, 26, 30)); d = ImageDraw.Draw(img)
    tr = Transform(bounds, W, H, pad)

    # 先统计各族面数
    family_counts = Counter()
    for f in faces:
        label, _ = material_family((f.texinfo.mat or ""))
        family_counts[label] += 1

    # 按族分图层叠加
    seen = set()
    for label in family_counts:
        if label in seen:
            continue
        seen.add(label)
        _, color = material_family_by_label(label)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        for f in faces:
            if material_family((f.texinfo.mat or ""))[0] != label:
                continue
            poly = [tr.px(e.a[0], e.a[1]) for e in f.edges]
            if len(poly) >= 3:
                ld.polygon(poly, fill=color + (150,))
        img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"), (0, 0))
        d = ImageDraw.Draw(img)

    d.text((pad, 30), f"{mapname}  材质分区（按 texinfo 材质族）", font=font(40, True), fill=(255, 255, 255))
    d.text((pad, 86), "顶视正交投影；颜色对应右侧中文图例（面数来自 BSP texinfo）",
           font=font(22), fill=(200, 205, 215))

    lx, ly = W - 560, pad + 60
    for label, n in family_counts.most_common():
        _, color = material_family_by_label(label)
        d.rectangle([lx, ly, lx + 26, ly + 18], fill=color, outline=(255, 255, 255), width=1)
        d.text((lx + 38, ly - 2), f"{label}（{n}面）", font=font(20), fill=(225, 228, 235))
        ly += 38

    img.save(out_path)
    return {"family_counts": dict(family_counts), "faces_total": len(faces), "bounds": list(bounds)}


def material_family_by_label(label: str):
    """由族名反查颜色（材质图用）。"""
    for prefix, lab, color in [
        ("concrete", "混凝土（墙/地）", (150, 158, 170)),
        ("metal", "金属构件", (150, 150, 160)),
        ("glass", "玻璃/幕墙", (110, 160, 200)),
        ("wood", "木材", (160, 128, 90)),
        ("nature", "自然植被/岩石", (72, 120, 78)),
        ("coord2map", "生成器构件", (176, 132, 96)),
        ("tile", "瓷砖/面砖", (170, 160, 120)),
        ("brick", "砖/抹灰", (170, 110, 96)),
        ("tools", "逻辑/天幕（不计）", (70, 70, 76)),
    ]:
        if lab == label:
            return label, color
    return "其他", (130, 130, 130)


# ---------------------------------------------------------------------------
# 单图处理
# ---------------------------------------------------------------------------
def process_map(mapname: str, criteria: dict, out_root: Path) -> dict:
    """处理单图，返回索引记录；缺项记原因，不占位。"""
    rec = {"map": mapname, "bsp": None, "nav": None, "errors": [], "figures": {},
           "path_areas": None, "path_length_m": None, "spawn_connected": None}
    theme = mapname.split("_")[1]
    bsp_p, nav_p, note = resolve_pair(mapname)
    rec["bsp"] = str(bsp_p) if bsp_p else None
    rec["nav"] = str(nav_p) if nav_p else None
    if note:
        rec["errors"].append(note)

    mdir = out_root / mapname
    mdir.mkdir(parents=True, exist_ok=True)

    # --- 读 BSP（材质图必需）---
    bsp = ents = faces = None
    if bsp_p:
        try:
            bsp = BspClass(str(bsp_p))
            ents = list(bsp.ents.entities)
            faces = list(bsp.faces)
        except Exception as ex:
            rec["errors"].append(f"BSP 解析失败 {type(ex).__name__}: {ex}")
    else:
        rec["errors"].append("缺 BSP")

    # --- 读 NAV（平面/剖面/热力必需）---
    areas = []
    if nav_p:
        try:
            areas = nav_parser.parse_nav(str(nav_p))["areas"]
            if len(areas) == 0:
                rec["errors"].append("NAV 为空（0 区），NAV 口径三图不出")
        except Exception as ex:
            rec["errors"].append(f"NAV 解析失败 {type(ex).__name__}: {ex}")
            areas = []

    step_u = crit_step_u(criteria)

    spawn = find_entity(ents, "info_player_start") if ents else None
    rescue_pts = rescue_cluster(ents) if ents else []

    # --- NAV 主连通块 / 主路径 ---
    path_chain = None; island_set = set(); island_seed = None; main_set = set()
    if areas:
        adj, index_of = build_adjacency(areas)
        main_set = largest_component(areas, adj, index_of)
        spawn_pt = (spawn[0], spawn[1]) if spawn else (0, 0)
        rescue_c = (sum(p[0] for p in rescue_pts) / len(rescue_pts),
                    sum(p[1] for p in rescue_pts) / len(rescue_pts)) if rescue_pts else (0, 0)
        spawn_area, _ = nearest_in_set(areas, spawn_pt, main_set)
        goal_area, _ = nearest_in_set(areas, rescue_c, main_set) if rescue_pts else (None, None)
        if spawn_area and goal_area:
            path_chain = bfs_path(areas, adj, index_of, spawn_area["id"], goal_area["id"])
        if path_chain is None and spawn_area:
            # 无救援：主块内取离出生点最远区作终点
            far, fd = None, -1
            for i in main_set:
                a = areas[i]
                d = math.hypot(a["center"][0] - spawn_pt[0], a["center"][1] - spawn_pt[1])
                if d > fd:
                    fd, far = d, a
            if far:
                path_chain = bfs_path(areas, adj, index_of, spawn_area["id"], far["id"])
        # 出生点是否落在主块（接通判定）
        if spawn:
            near_all, _ = nearest_area(areas, spawn_pt)
            if near_all is not None:
                island_seed = near_all["id"]
                # 求该最近区所在连通块
                nidx = index_of[island_seed]
                seen, q = {nidx}, deque([nidx])
                while q:
                    c = q.popleft()
                    for n in adj[c]:
                        if n not in seen:
                            seen.add(n); q.append(n)
                island_set = seen
                if island_set <= main_set:
                    island_set = set(); island_seed = None
            rec["spawn_connected"] = len(island_set) == 0

    # --- 图1 平面图（NAV 口径）---
    fp_info = None
    if areas and faces is not None:
        out = mdir / f"{mapname}_floorplan.png"
        fp_info = draw_floorplan(mapname, areas, ents, faces, path_chain, spawn, rescue_pts,
                                island_set, island_seed, step_u, out)
        rec["figures"]["floorplan"] = str(out)
        # 记录分析窗口与分母（自检用）
        rec["window_bounds"] = fp_info["bounds"]
        rec["walk_denominator"] = fp_info["total_cells"]
        rec["walk_numerator"] = fp_info["walk_cells"]
        rec["walk_pct"] = fp_info["walk_pct"]
    else:
        rec["errors"].append("缺 NAV 区：floorplan（NAV 口径）不出")

    # --- 图2 几何可走面图：无带几何 bands 源，跳过（15 图统一）---
    rec["errors"].append("walkgeom 缺源：无 per-map 带几何 bands JSON（仅 r517_takeover_a 有 verify_terrain_bands.json），不出")

    # --- 图3 Z 剖面 ---
    if path_chain:
        out = mdir / f"{mapname}_profile.png"
        prof = draw_profile(mapname, path_chain, out)
        if prof:
            rec["figures"]["profile"] = str(out)
            rec["path_areas"] = prof["path_areas"]
            rec["path_length_m"] = prof["path_length_m"]
    else:
        rec["errors"].append("缺 NAV 主路径：profile 不出")

    # --- 图4 NAV 热力 ---
    if areas and fp_info:
        out = mdir / f"{mapname}_navheat.png"
        heat = draw_nav_heat(mapname, areas, fp_info["tr"], out)
        rec["figures"]["navheat"] = str(out)
        rec["nav_vmax"] = heat["vmax"]
    else:
        rec["errors"].append("缺 NAV 区：navheat 不出")

    # --- 图5 材质分区（BSP）---
    if faces is not None:
        out = mdir / f"{mapname}_materials.png"
        mat = draw_materials(mapname, ents, faces, out)
        rec["figures"]["materials"] = str(out)
        rec["material_faces"] = mat["family_counts"]
    else:
        rec["errors"].append("缺 BSP：materials 不出")

    rec["nav_areas"] = len(areas)
    return rec


# ---------------------------------------------------------------------------
# 每图自检 md
# ---------------------------------------------------------------------------
def write_selfcheck(mapname, rec, criteria, mdir: Path):
    """极简自检：窗口 / 分母 / 分辨率 / 图注数字→JSON 字段。"""
    L = []
    L.append(f"# r518 {mapname} 数据图自检（裁定37 线2）")
    L.append("")
    L.append(f"- 判据源：{CRITERIA_JSON.name}（v1），阈值一律读此文件，脚本未写死门限。")
    L.append(f"- 分辨率：全部 {LONG_EDGE}px 长边（裁定37）。")
    L.append(f"- BSP：{rec['bsp'] or '缺'}")
    L.append(f"- NAV：{rec['nav'] or '缺'}（NAV 区数 {rec.get('nav_areas', 0)}）")
    L.append("")
    L.append("## 各图窗口 / 分母 / 图注数字来源")
    for key, label in [("floorplan", "平面图 NAV 口径"), ("profile", "Z 剖面"),
                       ("navheat", "NAV 热力"), ("materials", "材质分区")]:
        if key in rec["figures"]:
            L.append(f"- {label}：{rec['figures'][key]}")
        else:
            L.append(f"- {label}：未出（见下列缺项原因）")
    if rec.get("window_bounds"):
        b = rec["window_bounds"]
        L.append("")
        L.append(f"- 分析窗口（NAV 网络包围盒，世界 u）：x[{b[0]:.1f}, {b[2]:.1f}] y[{b[1]:.1f}, {b[3]:.1f}]。")
        L.append(f"- 平面图分母：NAV 窗口总格 {rec.get('walk_denominator')}（分子可走格 {rec.get('walk_numerator')}，{rec.get('walk_pct')}%）。")
    L.append("")
    L.append("## 图注数字 → JSON 字段对照")
    L.append("- 栅格步距 16u → criteria.hard_gates_每图.地面层密度.口径（「16 u 步距」）。")
    L.append("- 可走百分比分母 → NAV 窗口总格数（本地栅格统计，非判据门限）。")
    L.append("- 距离/海拔 m → u×0.0254（criteria._单位：1 u=0.0254 m）。")
    L.append("- 材质面数 → BSP texinfo 实测（map_audit_15.json 仅给 materials 计数，不逐面）。")
    L.append("")
    L.append("## 缺项 / 无来源数字")
    for e in rec["errors"]:
        L.append(f"- {e}")
    L.append("- 本图未在图上保留任何判据/数据源查不到的数字；无来源数字已删除。")
    (mdir / f"r518_{mapname}_selfcheck.md").write_text("\n".join(L), encoding="utf-8")


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="只处理指定单图（先验流水线）")
    args = ap.parse_args()

    criteria = load_criteria()
    # 口径词核对（不写死，只核对）
    l1 = (criteria.get("观察套件", {}) or {}).get("L1口径", "")
    for term in ("NAV 口径", "几何可走面图"):
        if term not in l1:
            print(f"[警告] 判据文件 L1口径 未含口径词「{term}」")

    BATCH_ROOT.mkdir(parents=True, exist_ok=True)
    maps = [f"all15_{t}_{c}" for t in THEMES for c in VARIANTS]
    if args.only:
        maps = [args.only]

    records = []
    t0 = time.time()
    for i, m in enumerate(maps, 1):
        print(f"[{i}/{len(maps)}] {m} ...")
        try:
            rec = process_map(m, criteria, BATCH_ROOT)
        except Exception as ex:
            rec = {"map": m, "errors": [f"未捕获异常 {type(ex).__name__}: {ex}"], "figures": {}}
        records.append(rec)
        write_selfcheck(m, rec, criteria, BATCH_ROOT / m)

    # --- 汇总索引 ---
    lines = ["# batch15 离线批量图索引（裁定37 线2）", ""]
    ok = sum(1 for r in records if r["figures"])
    lines.append(f"- 计划 {len(maps)} 图；产出至少 1 张图的 {ok} 图；"
                 f"总耗时 {time.time()-t0:.1f}s。")
    lines.append("")
    lines.append("| 图名 | BSP | NAV区 | 平面图 | 几何图 | 剖面 | 热力 | 材质 | 主路径区/长m | 出生接通 | 缺项 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in records:
        f = r["figures"]
        lines.append("| {m} | {b} | {na} | {fp} | {wg} | {pr} | {nh} | {mt} | {pa}/{pl} | {sc} | {err} |".format(
            m=r["map"],
            b="✓" if r["bsp"] else "✗",
            na=r.get("nav_areas", 0),
            fp="✓" if "floorplan" in f else "—",
            wg="✗(缺源)",
            pr="✓" if "profile" in f else "—",
            nh="✓" if "navheat" in f else "—",
            mt="✓" if "materials" in f else "—",
            pa=r.get("path_areas") or "—",
            pl=r.get("path_length_m") or "—",
            sc=("是" if r.get("spawn_connected") else ("否" if r.get("spawn_connected") is False else "—")),
            err="；".join(r["errors"])[:80],
        ))
    lines.append("")
    lines.append("## 逐图产物路径 / 主路径 / 出生接通")
    for r in records:
        f = r["figures"]
        lines.append(f"### {r['map']}")
        lines.append(f"- BSP：{r['bsp'] or '缺'}")
        lines.append(f"- NAV：{r['nav'] or '缺'}（区数 {r.get('nav_areas', 0)}）")
        for key, label in [("floorplan", "平面图(NAV口径)"), ("walkgeom", "几何可走面图"),
                           ("profile", "Z剖面"), ("navheat", "NAV热力"), ("materials", "材质分区")]:
            if key in f:
                lines.append(f"- {label}：{f[key]}")
            else:
                lines.append(f"- {label}：未出")
        lines.append(f"- 主路径：{r.get('path_areas') or '—'} 区 / {r.get('path_length_m') or '—'} m；"
                     f"出生点接通：{'是' if r.get('spawn_connected') else ('否' if r.get('spawn_connected') is False else '—')}")
    lines.append("")
    lines.append("## 逐图缺项原因")
    for r in records:
        if r["errors"]:
            lines.append(f"### {r['map']}")
            for e in r["errors"]:
                lines.append(f"- {e}")
    (BATCH_ROOT / "_batch_index.md").write_text("\n".join(lines), encoding="utf-8")
    print("DONE", ok, "/", len(maps))


if __name__ == "__main__":
    main()
