# -*- coding: utf-8 -*-
"""把 .nav 转成 R564 探针 P10b/X3 所需的 nav-polys JSON（不依赖已丢失的 _r526/navtool）。

口径与 r494_nav_conn_audit 完全一致：
  - 四方向连接 + 梯子连接按无向图展开；
  - 按连通块面积（area 个数）降序排名，最大连通块 comp_rank=1（主分量）；
  - 每条记录给出 nav 原始 id、中心点 center（3D）与 comp_rank，供探针按楼层桶统计。
用法：
  python tool/make_nav_polys.py <a.nav> --out out.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import deque
from typing import Any, Dict, List

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import nav_parser  # noqa: E402
from r494_nav_conn_audit import build_adjacency  # noqa: E402


def make_polys(nav_path: str) -> Dict[str, Any]:
    """读取 .nav 并输出带 comp_rank 的 area 列表。"""
    parsed = nav_parser.parse_nav(nav_path)
    areas: List[Dict[str, Any]] = parsed["areas"]
    adj = build_adjacency(areas)
    seen = [False] * len(areas)
    comps: List[List[int]] = []
    for start in range(len(areas)):
        if seen[start]:
            continue
        q = deque([start])
        seen[start] = True
        members: List[int] = []
        while q:
            cur = q.popleft()
            members.append(cur)
            for nxt in adj[cur]:
                if not seen[nxt]:
                    seen[nxt] = True
                    q.append(nxt)
        comps.append(members)
    comps.sort(key=len, reverse=True)
    rank_of = [0] * len(areas)
    size_of = [0] * len(areas)
    for rank, members in enumerate(comps, start=1):
        for m in members:
            rank_of[m] = rank
            size_of[m] = len(members)
    out_areas = []
    for i, a in enumerate(areas):
        # nav_parser 的 center 用 nw/se 平均；这里保持同口径，探针只做 x/y/z 分桶
        out_areas.append({
            "id": a["id"],
            "center": [round(float(a["center"][0]), 3),
                       round(float(a["center"][1]), 3),
                       round(float(a["center"][2]), 3)],
            "comp_rank": rank_of[i],
            "comp_areas": size_of[i],
        })
    return {"nav": os.path.abspath(nav_path), "areas_total": len(areas),
            "components": len(comps), "areas": out_areas}


def main() -> int:
    ap = argparse.ArgumentParser(description="生成 R564 探针 nav-polys JSON（带 comp_rank）")
    ap.add_argument("nav")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    data = make_polys(args.nav)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=1)
    n_main = sum(1 for a in data["areas"] if a["comp_rank"] == 1)
    print("NAV_POLYS_OK areas=%d comps=%d main=%d out=%s" % (
        data["areas_total"], data["components"], n_main, args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
