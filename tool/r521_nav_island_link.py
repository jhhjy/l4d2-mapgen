# -*- coding: utf-8 -*-
"""
r521_nav_island_link.py —— 把 NAV 里的"孤岛"翻成可施工的补连通清单。

做三件事：
  1) 用连通关系做并查集，切出所有连通块（分量），最大的那块记作 main；
  2) 逐个非 main 分量，找"它到 main 的最近一对区域"（三维中心距），
     算出水平缺口 u、高差 dz，以及按 nav_slope_limit=0.7 反推"还需多少水平进深"；
  3) 给出"连到 95% 至少要接哪几块"的最少集合（按分量面积从大到小累加）。

为什么要它：首图主连通 87.32%（2774/3177、25 块），差 95% 门槛缺 244 区。
只有把"缺哪几块、每块要加多长的台阶段"写成清单，补几何才不是瞎猜。

用法：
  py -3 r521_nav_island_link.py <x.nav> [--json 输出路径] [--target 0.95] [--slope 0.7]

数字口径：
  1 u = 1 inch = 0.0254 m；NAV 区域中心取 nw/se 的中点（与引擎 CNavArea::GetCenter 同口径的近似）。
"""
import json
import math
import os
import sys

# 允许在 tool 目录下直接运行：把自身目录加入搜索路径，导入同目录的 nav_parser
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nav_parser import parse_nav  # noqa: E402

U2M = 0.0254  # 1 u = 0.0254 m


def build_components(areas):
    """用并查集把区域按 connect 关系合并成连通块，返回 {根: [区域下标]}。"""
    n = len(areas)
    parent = list(range(n))

    def find(x):
        # 路径压缩（迭代写法，避免深递归）
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    # 区域 id → 下标；引擎里 connect 存的是区域 ID 而非下标
    id2idx = {a["id"]: i for i, a in enumerate(areas)}
    for i, a in enumerate(areas):
        for _dir, ids in a["connect"].items():
            for cid in ids:
                j = id2idx.get(cid)
                if j is not None:
                    union(i, j)

    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    return groups


def center(a):
    """区域中心（u）。优先用解析器给的 center。"""
    return a["center"]


def comp_bbox(areas, idxs):
    """分量包围盒与 z 跨度（u）。"""
    xs = [areas[i]["center"][0] for i in idxs]
    ys = [areas[i]["center"][1] for i in idxs]
    zs = [areas[i]["center"][2] for i in idxs]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def nearest_pair(areas, idxA, idxB):
    """两组区域里最近的一对（按中心三维距离），返回 (距离, 甲区下标, 乙区下标)。

    数量级：2774 × 222 ≈ 61 万对，纯 python 也在毫秒级，不需要 numpy。
    """
    best = (float("inf"), None, None)
    pts_b = [center(areas[j]) for j in idxB]
    for i in idxA:
        ax, ay, az = center(areas[i])
        for jj, (bx, by, bz) in zip(idxB, pts_b):
            d = (ax - bx) ** 2 + (ay - by) ** 2 + (az - bz) ** 2
            if d < best[0]:
                best = (d, i, jj)
    return math.sqrt(best[0]), best[1], best[2]


def main(argv):
    if len(argv) < 2:
        print("用法：py -3 r521_nav_island_link.py <x.nav> [--json out.json] [--target 0.95] [--slope 0.7]")
        return 2

    nav_path = argv[1]
    out_json = None
    target = 0.95
    slope = 0.7  # nav_slope_limit 的经验值（源码里是 cvar，默认 0.7 量级）
    if "--json" in argv:
        out_json = argv[argv.index("--json") + 1]
    if "--target" in argv:
        target = float(argv[argv.index("--target") + 1])
    if "--slope" in argv:
        slope = float(argv[argv.index("--slope") + 1])

    nav = parse_nav(nav_path)
    areas = nav["areas"]
    total = len(areas)
    groups = build_components(areas)

    # 最大分量 = main
    comps = sorted(groups.values(), key=len, reverse=True)
    main_idx = comps[0]
    main_ids = {areas[i]["id"] for i in main_idx}
    main_ratio = len(main_idx) / total

    rows = []
    for rank, idxs in enumerate(comps[1:], start=2):
        d, i, j = nearest_pair(areas, idxs, main_idx)
        a_isl, a_main = areas[i], areas[j]
        ax, ay, az = center(a_isl)
        bx, by, bz = center(a_main)
        dx, dy, dz = bx - ax, by - ay, bz - az
        xy = math.hypot(dx, dy)          # 水平缺口
        dz_abs = abs(dz)
        # 现有几何的坡度（高差 / 水平缺口）；缺口为 0 时视为无穷陡
        cur_slope = (dz_abs / xy) if xy > 0.5 else float("inf")
        # 按 slope 上限反推：要走完这段高差，最少需要多少水平进深
        need_xy = dz_abs / slope
        # 还缺多少水平进深（要加多长的台阶/斜坡）
        borrow = max(0.0, need_xy - xy)
        verdict = "坡度可走·缺连接缝" if cur_slope <= slope else "需台阶/斜坡"
        rows.append({
            "分量名次": rank,
            "区域数": len(idxs),
            "占比": round(len(idxs) / total, 4),
            "包围盒u": [round(v, 1) for v in comp_bbox(areas, idxs)],
            "岛代表区": a_isl["id"],
            "主代表区": a_main["id"],
            "三维距离u": round(d, 1),
            "三维距离m": round(d * U2M, 2),
            "水平缺口u": round(xy, 1),
            "水平缺口m": round(xy * U2M, 2),
            "高差dz_u": round(dz, 1),
            "高差dz_m": round(dz * U2M, 2),
            "现有坡度": None if cur_slope == float("inf") else round(cur_slope, 3),
            "需水平进深u": round(need_xy, 1),
            "还缺进深u": round(borrow, 1),
            "还缺进深m": round(borrow * U2M, 2),
            "判定": verdict,
        })

    # 连到目标比例至少要接哪几块：按分量从大到小累加
    need_areas = math.ceil(total * target) - len(main_idx)
    picked, acc = [], 0
    for idxs, r in zip(comps[1:], rows):
        if acc >= need_areas:
            break
        picked.append(idxs)
        acc += len(idxs)

    result = {
        "file": nav_path,
        "总区域": total,
        "分量数": len(comps),
        "主连通区域": len(main_idx),
        "主连通比例": round(main_ratio, 4),
        "孤立区域": total - len(main_idx),
        "目标比例": target,
        "达标差区数": need_areas,
        "最少需接分量": len(picked),
        "最少接后比例": round((len(main_idx) + acc) / total, 4),
        "坡度上限": slope,
        "孤岛清单": rows,
    }

    # 控制台输出：主表 + 结论
    print("== %s" % nav_path)
    print("总区 %d / 分量 %d / 主连通 %d（%.2f%%）/ 孤立 %d"
          % (total, len(comps), len(main_idx), main_ratio * 100, total - len(main_idx)))
    if need_areas <= 0:
        print("== 已达 %.0f%% 门槛，无需补连通" % (target * 100))
    else:
        print("== 达标（%.0f%% = %d 区）还缺 %d 区；最少接 %d 块，接后 %.2f%%"
              % (target * 100, math.ceil(total * target), need_areas,
                 len(picked), (len(main_idx) + acc) / total * 100))
    print("名次 区域数 占比%%  岛区   主区   水平缺口u 高差u   现有坡度 还缺进深u 判定")
    for r in rows[:15]:
        print("%4d %6d %6.2f %6d %6d %9.1f %7.1f %9s %9.1f %s"
              % (r["分量名次"], r["区域数"], r["占比"] * 100, r["岛代表区"], r["主代表区"],
                 r["水平缺口u"], r["高差dz_u"], r["现有坡度"], r["还缺进深u"], r["判定"]))

    if out_json:
        with open(out_json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=1)
        print("== 已写 %s" % out_json)
    return 0 if need_areas <= 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
