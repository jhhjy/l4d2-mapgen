# -*- coding: utf-8 -*-
"""r570_glass_audit.py —— 玻璃专项（F8 落地玻璃 / F7 西翼 / F3 玻璃廊桥）NAV 覆盖审计。

判据：
  1) 廊桥包围盒（世界 x[-4058,-3914], y[-2580,-2380], z[910,1050]）内必须存在 NAV 区域；
  2) 这些区域必须全部落在整图主连通块（最大连通块）内，否则桥面走不上去；
  3) 给出桥面区域数、中心坐标范围与所在连通块大小，写入 JSON 证据。
用法：python tool/r570_glass_audit.py <city_c3.gen.nav> --json out.json
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav_parser  # noqa: E402
import r494_nav_conn_audit as audit  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nav")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    parsed = nav_parser.parse_nav(a.nav)
    areas = parsed["areas"]
    adj = audit.build_adjacency(areas)

    # 求每个区域所属连通块编号与最大块
    comp_id = {}
    comps = []
    for start in range(len(areas)):
        if start in comp_id:
            continue
        stack = [start]
        comp_id[start] = len(comps)
        members = []
        while stack:
            cur = stack.pop()
            members.append(cur)
            for nxt in adj[cur]:
                if nxt not in comp_id:
                    comp_id[nxt] = len(comps)
                    stack.append(nxt)
        comps.append(members)
    main_ci = max(range(len(comps)), key=lambda i: len(comps[i]))
    main_size = len(comps[main_ci])

    # 廊桥世界包围盒：塔心 (-3404.409,-3370) gz=483，桥局部 x[-648,-520] y[800,984] z[432,560]
    cx, cy, gz = -3404.409444, -3370.0, 483.0
    box = (cx - 660, cx - 508, cy + 792, cy + 990, gz + 424, gz + 580)
    bridge = []
    for i, ar in enumerate(areas):
        x, y, z = ar["center"]
        if box[0] <= x <= box[1] and box[2] <= y <= box[3] and box[4] <= z <= box[5]:
            bridge.append({
                "id": ar["id"],
                "center": [round(x, 1), round(y, 1), round(z, 1)],
                "in_main": comp_id[i] == main_ci,
                "comp_size": len(comps[comp_id[i]]),
            })
    bridge.sort(key=lambda r: r["center"][1])
    res = {
        "nav": a.nav,
        "areas_total": len(areas),
        "components": len(comps),
        "main_component_areas": main_size,
        "main_share": round(main_size / max(1, len(areas)), 4),
        "bridge_bbox_world": [round(v, 1) for v in box],
        "bridge_areas": len(bridge),
        "bridge_all_in_main": bool(bridge) and all(b["in_main"] for b in bridge),
        "bridge_area_list": bridge,
    }
    txt = json.dumps(res, ensure_ascii=False, indent=2)
    if a.json:
        open(a.json, "w", encoding="utf-8").write(txt)
    print("bridge_areas=%d all_in_main=%s areas_total=%d main_share=%.4f" % (
        res["bridge_areas"], res["bridge_all_in_main"], res["areas_total"], res["main_share"]))
    for b in bridge[:20]:
        print("  area %5d center=%s in_main=%s comp=%d" % (b["id"], b["center"], b["in_main"], b["comp_size"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())