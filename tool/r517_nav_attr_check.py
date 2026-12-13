# -*- coding: utf-8 -*-
# R517 腿I：孤立区是否落入 attr 盒 / 是否贴门（只读）
# 输出：attr 盒内主/孤立区数；每个孤立块到两扇门实体 origin 的三维最近距离。
import json
import math
import sys, os
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav_parser  # noqa: E402

NAV_PATH = r"D:\L4D2_Work\_r517\rp5_takeover\r517_c32_pass1_restored.nav"
OUT = r"D:\L4D2_Work\_r517\observe\saferoom_door\nav_attr_check.json"

ATTR = {
    "start_cp": {"x0": 2125.17, "x1": 2525.17, "y0": -738.71, "y1": -338.71,
                 "z0": 1276.0, "z1": 1300.0},
    "rescue_cp": {"x0": -2778.75, "x1": -2378.75, "y0": -764.14, "y1": -364.14,
                  "z0": 1276.0, "z1": 1300.0},
}
# 两扇门实体 origin（VMF 实测）
DOORS = {
    "doorA_checkpoint_entrance": (2325.17, -538.71, 1277.0),
    "doorB_checkpoint_entrance": (-2578.75, -564.14, 1277.0),
}


def in_box(a, box):
    return (box["x0"] <= a["center"][0] <= box["x1"] and
            box["y0"] <= a["center"][1] <= box["y1"] and
            box["z0"] <= a["center"][2] <= box["z1"])


def main():
    nav = nav_parser.parse_nav(NAV_PATH)
    areas = nav["areas"]
    by_id = {a["id"]: a for a in areas}
    adj = {a["id"]: set() for a in areas}
    for a in areas:
        for d in ("north", "east", "south", "west"):
            for t in a["connect"].get(d, []):
                if t in adj:
                    adj[a["id"]].add(t); adj[t].add(a["id"])
    seen = set(); comps = []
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

    # attr 盒内分区统计
    attr_stat = {}
    for name, box in ATTR.items():
        inside_main = [a["id"] for a in areas if a["id"] in main_set and in_box(a, box)]
        inside_orph = [a["id"] for a in areas if a["id"] not in main_set and in_box(a, box)]
        attr_stat[name] = {"main": len(inside_main), "orphan": len(inside_orph),
                           "orphan_ids": inside_orph}

    # 每个非主分量到两扇门 origin 的三维最近距离
    rows = []
    for comp in comps[1:]:
        ms = [by_id[i] for i in comp]
        dA = min(math.dist(m["center"], DOORS["doorA_checkpoint_entrance"]) for m in ms)
        dB = min(math.dist(m["center"], DOORS["doorB_checkpoint_entrance"]) for m in ms)
        rows.append({
            "n": len(comp),
            "ids": comp[:5] + (["..."] if len(comp) > 5 else []),
            "d_to_doorA": round(dA, 1),
            "d_to_doorB": round(dB, 1),
            "z": [round(min(m["center"][2] for m in ms), 1),
                  round(max(m["center"][2] for m in ms), 1)],
        })
    rows.sort(key=lambda r: min(r["d_to_doorA"], r["d_to_doorB"]))

    result = {"attr_stat": attr_stat, "orphan_to_door": rows}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("attr 盒内主/孤立区：", json.dumps(attr_stat, ensure_ascii=False))
    print("\n离门最近的 5 个孤立块：")
    for r in rows[:5]:
        print(f"  n={r['n']} dA={r['d_to_doorA']} dB={r['d_to_doorB']} z={r['z']} ids={r['ids']}")


if __name__ == "__main__":
    main()
