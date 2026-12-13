# -*- coding: utf-8 -*-
# r517_walkable_area.py —— 用官方 .nav 实测“真正可走的地面”，修正外接盒尺度基线
#
# 为什么要做这一步：
#   r517_learn_level_scale_baseline.md 用的是 BSP/VMF 外接盒，明确留了缺口
#   “外接盒 ≠ 可走面积”。本脚本直接解析官方 24 张图的 .nav：
#   1) 取最大连通块（玩家实际能走的主图，排除掉孤岛/未连通区域）
#   2) 把每个 NAV 区域当成轴对齐矩形，在 8u 网格上做并集，得到“平面可走投影”
#   3) 同时给出 NAV 全部区域的外接盒，算“投影密度”
#   4) 把 Z 方向的重叠用 rect_sum / union 的层数因子单独记账，避免多层图被误读成“面积翻倍”
#
# 关键口径：
#   - Source 1 unit = 1 inch，1 m = 39.37 u（与仓库既有桥图纸一致）
#   - 8u 网格 = 0.203 m；边缘量化误差约“周长 × 0.1 m”，对大图可忽略
#   - “可走投影”是二维占地，不是三维表面积；楼里上下两层重叠只算一次
#
# 用法：
#   py -3 tool\r517_walkable_area.py --nav-dir D:\...\loose_archive\20261210-2214 --out-csv ... --out-json ...
#   py -3 tool\r517_walkable_area.py --nav-dir <dir> --with-bsp-envelope
#
# 本文件所有函数带中文注释。

import argparse
import csv
import heapq
import json
import math
import os
import re
import statistics as st
import sys

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOL_DIR)

import nav_parser  # noqa: E402
import r494_nav_conn_audit as nav_audit  # noqa: E402

U_PER_M = 39.37      # Source：1 m = 39.37 u
CELL_U = 8.0         # 平面并集栅格，8u≈0.203m（16u 在窄图上有 3% 量化误差，过粗）
CAMPAIGN_RE = re.compile(r"^c[1-5]m[1-5]_")


def largest_component_members(areas):
    """返回最大连通块的区域下标列表；连通口径复用 r494 的四方向+梯子无向图。"""
    adj = nav_audit.build_adjacency(areas)
    seen = [False] * len(areas)
    best = []
    for start in range(len(areas)):
        if seen[start]:
            continue
        stack = [start]
        seen[start] = True
        members = []
        while stack:
            cur = stack.pop()
            members.append(cur)
            for nxt in adj[cur]:
                if not seen[nxt]:
                    seen[nxt] = True
                    stack.append(nxt)
        if len(members) > len(best):
            best = members
    return best


def rect_union_stats(areas, members, cell_u=CELL_U):
    """把成员区域按 8u 栅格做二维并集，返回投影面积、占地包围盒、层数因子。

    每个 NAV 区域是轴对齐矩形（nw/se 两个对角，NE/SW 只给高度），
    所以在 XY 平面上可以直接当成矩形铺格子。
    """
    if not members:
        return None

    min_x = min(min(areas[i]["nw"][0], areas[i]["se"][0]) for i in members)
    max_x = max(max(areas[i]["nw"][0], areas[i]["se"][0]) for i in members)
    min_y = min(min(areas[i]["nw"][1], areas[i]["se"][1]) for i in members)
    max_y = max(max(areas[i]["nw"][1], areas[i]["se"][1]) for i in members)

    # 栅格宽高；加 2 格余量，避免浮点边界把最外一圈切掉
    grid_w = max(1, int(math.ceil((max_x - min_x) / cell_u)) + 2)
    grid_h = max(1, int(math.ceil((max_y - min_y) / cell_u)) + 2)

    rows = [bytearray(grid_w) for _ in range(grid_h)]
    rect_sum_u2 = 0.0
    for i in members:
        a = areas[i]
        x0, x1 = sorted((a["nw"][0], a["se"][0]))
        y0, y1 = sorted((a["nw"][1], a["se"][1]))
        rect_sum_u2 += max(0.0, x1 - x0) * max(0.0, y1 - y0)

        ix0 = max(0, int((x0 - min_x) / cell_u))
        ix1 = min(grid_w, int(math.ceil((x1 - min_x) / cell_u)))
        iy0 = max(0, int((y0 - min_y) / cell_u))
        iy1 = min(grid_h, int(math.ceil((y1 - min_y) / cell_u)))
        if ix1 <= ix0 or iy1 <= iy0:
            continue
        for iy in range(iy0, iy1):
            rows[iy][ix0:ix1] = b"\x01" * (ix1 - ix0)

    # 统计被覆盖的格子，并求真实占地包围盒（用格子边界，不是 NAV 区域角点）
    covered = 0
    foot_min_ix = grid_w
    foot_max_ix = -1
    foot_min_iy = grid_h
    foot_max_iy = -1
    for iy, row in enumerate(rows):
        cnt = row.count(1)
        if not cnt:
            continue
        covered += cnt
        first = row.find(1)
        last = row.rfind(1)
        foot_min_ix = min(foot_min_ix, first)
        foot_max_ix = max(foot_max_ix, last)
        foot_min_iy = min(foot_min_iy, iy)
        foot_max_iy = max(foot_max_iy, iy)

    union_u2 = covered * cell_u * cell_u
    foot_x_u = (foot_max_ix + 1 - foot_min_ix) * cell_u
    foot_y_u = (foot_max_iy + 1 - foot_min_iy) * cell_u

    return {
        "union_u2": union_u2,
        "union_m2": union_u2 / (U_PER_M * U_PER_M),
        "rect_sum_m2": rect_sum_u2 / (U_PER_M * U_PER_M),
        "layer_factor": (rect_sum_u2 / union_u2) if union_u2 else 0.0,
        "nav_bbox_x_m": (max_x - min_x) / U_PER_M,
        "nav_bbox_y_m": (max_y - min_y) / U_PER_M,
        "nav_bbox_area_m2": (max_x - min_x) * (max_y - min_y) / (U_PER_M * U_PER_M),
        "foot_bbox_x_m": foot_x_u / U_PER_M,
        "foot_bbox_y_m": foot_y_u / U_PER_M,
        "foot_bbox_area_m2": (foot_x_u * foot_y_u) / (U_PER_M * U_PER_M),
        "foot_density": (union_u2 / ((max_x - min_x) * (max_y - min_y))) if (max_x > min_x and max_y > min_y) else 0.0,
        "foot_bbox_density": (union_u2 / (foot_x_u * foot_y_u)) if (foot_x_u > 0 and foot_y_u > 0) else 0.0,
        "cell_u": cell_u,
        "grid_w": grid_w,
        "grid_h": grid_h,
    }


def _dist3(a, b):
    """两个 NAV 区域中心的 3D 欧氏距离（单位 u）。"""
    dx = a["center"][0] - b["center"][0]
    dy = a["center"][1] - b["center"][1]
    dz = a["center"][2] - b["center"][2]
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def dijkstra(adj, areas, members, src):
    """在最大连通块内跑 Dijkstra；边权 = 两个区域中心的 3D 距离。

    返回 (dist, parent) 两个列表，非成员节点距离为 inf。
    """
    n = len(areas)
    dist = [float("inf")] * n
    parent = [-1] * n
    allowed = set(members)
    dist[src] = 0.0
    heap = [(0.0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d != dist[u]:
            continue
        for v in adj[u]:
            if v not in allowed:
                continue
            nd = d + _dist3(areas[u], areas[v])
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heapq.heappush(heap, (nd, v))
    return dist, parent


def graph_diameter(areas, members):
    """两趟 Dijkstra 近似 NAV 路网直径，返回米、端点下标与绕行比。

    说明：两趟扫描在一般图上不是严格最优（树上是精确的），
    但用来做“这张图最长要走多远”的量级判断足够；结果标注为“近似”。
    """
    if not members:
        return None
    adj = nav_audit.build_adjacency(areas)
    # 第一趟从面积最大的区域出发，避免从边角死角起步
    seed = max(members, key=lambda i: areas[i]["size_x"] * areas[i]["size_y"])
    d1, _ = dijkstra(adj, areas, members, seed)
    f1 = max(members, key=lambda i: d1[i])
    d2, _ = dijkstra(adj, areas, members, f1)
    f2 = max(members, key=lambda i: d2[i])
    straight_u = _dist3(areas[f1], areas[f2])
    return {
        "diam_m": d2[f2] / U_PER_M,
        "diam_end_a_id": areas[f1]["id"],
        "diam_end_b_id": areas[f2]["id"],
        "diam_straight_m": straight_u / U_PER_M,
        "diam_detour": (d2[f2] / straight_u) if straight_u else 0.0,
    }


def analyze_nav(path, with_diameter=False):
    """解析单张 .nav 并返回主连通块的可走面积统计。"""
    parsed = nav_parser.parse_nav(path)
    areas = parsed["areas"]
    members = largest_component_members(areas)
    stats = rect_union_stats(areas, members)

    zs = [areas[i]["center"][2] for i in members]
    result = {
        "map": os.path.basename(path)[:-4],
        "nav_file": os.path.basename(path),
        "areas_total": len(areas),
        "main_areas": len(members),
        "main_area_share": (len(members) / len(areas)) if areas else 0.0,
        "outside_main": len(areas) - len(members),
        "ladders": len(parsed.get("ladders") or []),
        "z_min_m": min(zs) / U_PER_M if zs else 0.0,
        "z_max_m": max(zs) / U_PER_M if zs else 0.0,
        "z_span_m": (max(zs) - min(zs)) / U_PER_M if zs else 0.0,
    }
    if stats:
        result.update(stats)
    if with_diameter:
        result.update(graph_diameter(areas, members) or {})
    return result


def bsp_envelope(path):
    """读 BSP 全部顶点，按 1–99 分位裁剪求外接盒（与尺度基线同口径）。"""
    import srctools.bsp as bspmod

    bsp = bspmod.BSP(path)
    vs = list(bsp.vertexes)
    xs = [v[0] for v in vs]
    ys = [v[1] for v in vs]
    zs = [v[2] for v in vs]

    def pct(vals, p):
        s = sorted(vals)
        k = (len(s) - 1) * p / 100.0
        lo = int(k)
        hi = min(lo + 1, len(s) - 1)
        f = k - lo
        return s[lo] * (1 - f) + s[hi] * f

    return {
        "vertexes": len(vs),
        "bsp_x_m": (pct(xs, 99) - pct(xs, 1)) / U_PER_M,
        "bsp_y_m": (pct(ys, 99) - pct(ys, 1)) / U_PER_M,
        "bsp_z_m": (pct(zs, 99) - pct(zs, 1)) / U_PER_M,
        "bsp_area_m2": ((pct(xs, 99) - pct(xs, 1)) * (pct(ys, 99) - pct(ys, 1))) / (U_PER_M * U_PER_M),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nav-dir", required=True, help="放 .nav 的目录")
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--with-bsp-envelope", action="store_true", help="同目录有同名 .bsp 时，额外读 BSP 1–99 外接盒")
    ap.add_argument("--with-diameter", action="store_true", help="额外跑两趟 Dijkstra，估算 NAV 路网近似直径")
    args = ap.parse_args()

    navs = sorted(
        os.path.join(args.nav_dir, n)
        for n in os.listdir(args.nav_dir)
        if n.lower().endswith(".nav") and CAMPAIGN_RE.match(n)
    )
    if not navs:
        raise SystemExit("目录里没有 c*m*.nav：" + args.nav_dir)

    rows = []
    for nav_path in navs:
        r = analyze_nav(nav_path, with_diameter=args.with_diameter)
        if args.with_bsp_envelope:
            bsp_path = nav_path[:-4] + ".bsp"
            if os.path.exists(bsp_path):
                env = bsp_envelope(bsp_path)
                r.update(env)
                if r.get("bsp_area_m2"):
                    r["walk_over_bsp_env"] = r["union_m2"] / r["bsp_area_m2"]
        rows.append(r)
        print("%-24s areas=%5d main=%5d  foot=%7.0f m2  navbox=%7.0f m2  density=%.1f%%  layer=%.2f  z=%.1f~%.1f%s" % (
            r["map"], r["areas_total"], r["main_areas"], r.get("union_m2", 0),
            r.get("nav_bbox_area_m2", 0), r.get("foot_density", 0) * 100,
            r.get("layer_factor", 0), r["z_min_m"], r["z_max_m"],
            ("  diam=%.0f m (绕行 %.2fx)" % (r["diam_m"], r["diam_detour"])) if r.get("diam_m") else ""))

    # 统一的 CSV 列；缺少 BSP 外接盒时留空
    fields = [
        "map", "nav_file", "areas_total", "main_areas", "main_area_share", "outside_main", "ladders",
        "union_m2", "rect_sum_m2", "layer_factor",
        "nav_bbox_x_m", "nav_bbox_y_m", "nav_bbox_area_m2",
        "foot_bbox_x_m", "foot_bbox_y_m", "foot_bbox_area_m2", "foot_density",
        "z_min_m", "z_max_m", "z_span_m",
        "vertexes", "bsp_x_m", "bsp_y_m", "bsp_z_m", "bsp_area_m2", "walk_over_bsp_env",
        "diam_m", "diam_straight_m", "diam_detour", "diam_end_a_id", "diam_end_b_id",
        "cell_u", "grid_w", "grid_h",
    ]
    with open(args.out_csv, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})

    with open(args.out_json, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)

    print("\n已写出 CSV：" + args.out_csv)
    print("已写出 JSON：" + args.out_json)

    # 终端里直接给核心分位数，方便写笔记
    foot = [r["union_m2"] for r in rows if r.get("union_m2")]
    dens = [r["foot_density"] for r in rows if r.get("foot_density")]
    if foot:
        q = st.quantiles(foot, n=4, method="inclusive")
        print("\n可走投影面积 m²：min %.0f  Q1 %.0f  中位 %.0f  Q3 %.0f  max %.0f" % (
            min(foot), q[0], st.median(foot), q[2], max(foot)))
    if dens:
        q = st.quantiles(dens, n=4, method="inclusive")
        print("NAV 外接盒内密度：min %.1f%%  Q1 %.1f%%  中位 %.1f%%  Q3 %.1f%%  max %.1f%%" % (
            min(dens) * 100, q[0] * 100, st.median(dens) * 100, q[2] * 100, max(dens) * 100))


if __name__ == "__main__":
    main()
