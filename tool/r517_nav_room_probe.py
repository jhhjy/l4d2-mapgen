# -*- coding: utf-8 -*-
# R517 腿I：NAV 房间覆盖与近门孤立块细查（只读）
# 1) 主分量是否覆盖两间 attr 盒；2) 洞口两侧主分量区；3) 近救援洞的 #1/#20 成员明细。
import json
import sys, os
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav_parser  # noqa: E402

NAV_PATH = r"D:\L4D2_Work\_r517\rp5_takeover\r517_c32_pass1_restored.nav"
OUT = r"D:\L4D2_Work\_r517\observe\saferoom_door\nav_room_probe.json"

START_BOX = {"x0": 2125.17, "x1": 2525.17, "y0": -738.71, "y1": -338.71,
             "z0": 1276.0, "z1": 1300.0}
RESCUE_BOX = {"x0": -2778.75, "x1": -2378.75, "y0": -764.14, "y1": -364.14,
              "z0": 1276.0, "z1": 1300.0}
START_GAP = {"x0": 2269.17, "x1": 2381.17, "y0": -738.71, "y1": -722.71}
RESCUE_GAP = {"x0": -2634.75, "x1": -2522.75, "y0": -764.14, "y1": -748.14}


def box_overlap_area(a, box):
    """NAV 区(矩形 nw/se 投影)与 xy 盒是否相交。"""
    ax0, ay0 = a["nw"][0], a["nw"][1]
    ax1, ay1 = a["se"][0], a["se"][1]
    return not (ax1 < box["x0"] or ax0 > box["x1"] or
                ay1 < box["y0"] or ay0 > box["y1"])


def main():
    nav = nav_parser.parse_nav(NAV_PATH)
    areas = nav["areas"]
    by_id = {a["id"]: a for a in areas}

    # 四方向邻接 + BFS（同 orphan_ids）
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

    report = {"main_areas": len(main_set)}

    # 1) attr 盒内主分量区统计
    for name, box in (("start_cp", START_BOX), ("rescue_cp", RESCUE_BOX)):
        inside_main = [a["id"] for a in areas
                       if a["id"] in main_set and box_overlap_area(a, box)]
        report[f"{name}_main_areas"] = len(inside_main)

    # 2) 洞口 96u 内主分量区
    for name, gap in (("start_gap", START_GAP), ("rescue_gap", RESCUE_GAP)):
        near = []
        for a in areas:
            if a["id"] not in main_set:
                continue
            ax0, ay0 = min(a["nw"][0], a["se"][0]), min(a["nw"][1], a["se"][1])
            ax1, ay1 = max(a["nw"][0], a["se"][0]), max(a["nw"][1], a["se"][1])
            if not (ax1 < gap["x0"] - 96 or ax0 > gap["x1"] + 96 or
                    ay1 < gap["y0"] - 96 or ay0 > gap["y1"] + 96):
                near.append({"id": a["id"], "c": a["center"],
                             "z": round(a["center"][2], 2),
                             "size": [round(a["size_x"], 1), round(a["size_y"], 1)]})
        report[f"{name}_main_near"] = near

    # 3) 找 #1（222 区）与 #20（singleton，质心 -2275,-337.5,2299）
    # 重新按大小取非主分量
    orphan_comps = [c for c in comps[1:]]
    target = []
    for c in orphan_comps:
        if len(c) == 222:
            target.append(("comp_222", c))
        if len(c) == 1 and abs(by_id[c[0]]["center"][0] - -2275) < 1 and \
           abs(by_id[c[0]]["center"][1] - -337.5) < 1:
            target.append(("comp_singleton_rescueattr", c))

    detail = {}
    for label, members in target:
        ms = [by_id[i] for i in members]
        cx = sum(m["center"][0] for m in ms) / len(ms)
        cy = sum(m["center"][1] for m in ms) / len(ms)
        cz = sum(m["center"][2] for m in ms) / len(ms)
        zs = [m["center"][2] for m in ms]
        detail[label] = {
            "n": len(members),
            "centroid": [round(cx, 2), round(cy, 2), round(cz, 2)],
            "z_min": round(min(zs), 2), "z_max": round(max(zs), 2),
            "member_sample": [
                {"id": m["id"], "c": m["center"], "z": round(m["center"][2], 2)}
                for m in ms[:8]
            ],
        }
    report["target_detail"] = detail

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1)[:6000])


if __name__ == "__main__":
    main()
