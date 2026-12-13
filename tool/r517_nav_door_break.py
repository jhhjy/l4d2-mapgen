# -*- coding: utf-8 -*-
# R517 腿I：NAV 孤立分量与安全门断点分析脚本（只读，不改 NAV）
# 口径：四方向连接表 BFS（同 r517_orphan_ids.py），主分量=最大块；
# 对每个非主分量输出：成员区 id、质心(x,y,z)、面积 m²、区数、
# 到门洞/门框/门槛/attr 盒的最近距离，并按启发式先打断因初标，人工复核。
import json
import math
import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav_parser  # noqa: E402

NAV_PATH = r"D:\L4D2_Work\_r517\rp5_takeover\r517_c32_pass1_restored.nav"
OUT = r"D:\L4D2_Work\_r517\observe\saferoom_door\nav_door_break.json"

# 门洞/门框/门槛/参照点（来自 VMF 实测刷子 bbox）
# 起点安全室南墙洞口：x 2269.17~2381.17, y -738.71~-722.71, 地 z1276, 过梁底 z1404
START_GAP = {"x0": 2269.17, "x1": 2381.17, "y0": -738.71, "y1": -722.71,
             "floor_z": 1276.0, "lintel_z": 1404.0}
# 救援室南墙洞口：x -2634.75~-2522.75, y -764.14~-748.14
RESCUE_GAP = {"x0": -2634.75, "x1": -2522.75, "y0": -764.14, "y1": -748.14,
              "floor_z": 1276.0, "lintel_z": 1404.0}
# attr paint 盒（func_nav_attribute_region 实测）
ATTR_BOXES = {
    "start_cp": {"x0": 2125.17, "x1": 2525.17, "y0": -738.71, "y1": -338.71,
                 "z0": 1276.0, "z1": 1300.0},
    "rescue_cp": {"x0": -2778.75, "x1": -2378.75, "y0": -764.14, "y1": -364.14,
                  "z0": 1276.0, "z1": 1300.0},
}


def point_to_rect_xy(px, py, rect):
    """点到矩形(xy)最近距离（二维），内部为 0。"""
    dx = max(rect["x0"] - px, 0.0, px - rect["x1"])
    dy = max(rect["y0"] - py, 0.0, py - rect["y1"])
    return math.hypot(dx, dy)


def main():
    nav = nav_parser.parse_nav(NAV_PATH)
    areas = nav["areas"]
    by_id = {a["id"]: a for a in areas}

    # 四方向邻接（同 r517_orphan_ids.py，不含梯子）
    adj = {a["id"]: set() for a in areas}
    for a in areas:
        for d in ("north", "east", "south", "west"):
            for t in a["connect"].get(d, []):
                if t in adj:
                    adj[a["id"]].add(t)
                    adj[t].add(a["id"])

    seen = set()
    comps = []
    for start in adj:
        if start in seen:
            continue
        q = deque([start]); seen.add(start); comp = []
        while q:
            cur = q.popleft(); comp.append(cur)
            for nb in adj[cur]:
                if nb not in seen:
                    seen.add(nb); q.append(nb)
        comps.append(sorted(comp))

    comps.sort(key=len, reverse=True)
    main_set = set(comps[0])
    orphan_comps = comps[1:]

    def comp_record(member_ids):
        """汇总一个分量：质心、面积、bbox、到参照点距离。"""
        members = [by_id[i] for i in member_ids]
        cx = sum(m["center"][0] for m in members) / len(members)
        cy = sum(m["center"][1] for m in members) / len(members)
        cz = sum(m["center"][2] for m in members) / len(members)
        area_m2 = sum(m["size_x"] * m["size_y"] for m in members) * 0.00064516
        # 到起点洞口（矩形 y 带）的最近二维距离（取全体成员中心最小值）
        d_start = min(point_to_rect_xy(m["center"][0], m["center"][1], START_GAP)
                      for m in members)
        d_rescue = min(point_to_rect_xy(m["center"][0], m["center"][1], RESCUE_GAP)
                       for m in members)
        # 到 attr 盒最近距离
        d_attr = min(
            min(point_to_rect_xy(m["center"][0], m["center"][1], box)
                for m in members)
            for box in ATTR_BOXES.values())
        zs = [m["center"][2] for m in members]
        return {
            "area_count": len(member_ids),
            "centroid": [round(cx, 2), round(cy, 2), round(cz, 2)],
            "area_m2": round(area_m2, 3),
            "z_min": round(min(zs), 2), "z_max": round(max(zs), 2),
            "d_to_start_gap": round(d_start, 2),
            "d_to_rescue_gap": round(d_rescue, 2),
            "d_to_attr": round(d_attr, 2),
            "member_ids": member_ids,
        }

    main_rec = comp_record(list(main_set))
    orphan_recs = [comp_record(c) for c in orphan_comps]

    result = {
        "nav": NAV_PATH,
        "areas_total": len(areas),
        "main_component_areas": len(main_set),
        "orphan_component_count": len(orphan_comps),
        "orphan_area_total": sum(r["area_count"] for r in orphan_recs),
        "main": main_rec,
        "orphans": orphan_recs,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)

    print(f"总区={len(areas)} 主={len(main_set)} 孤立块={len(orphan_comps)} "
          f"孤立区={result['orphan_area_total']}")
    print("== 距起点洞口/救援洞口/attr 盒 512u 内的孤立块 ==")
    for r in orphan_recs:
        if (r["d_to_start_gap"] <= 512 or r["d_to_rescue_gap"] <= 512
                or r["d_to_attr"] <= 512):
            print(f"  区数={r['area_count']:>3} 面积={r['area_m2']:>8.3f}m² "
                  f"质心={r['centroid']} d起点={r['d_to_start_gap']} "
                  f"d救援={r['d_to_rescue_gap']} dattr={r['d_to_attr']}")
    print("写出:", OUT)


if __name__ == "__main__":
    main()
