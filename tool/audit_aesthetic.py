# -*- coding: utf-8 -*-
"""第三十七批后美学审计：检查 11 图 detail 道具的离地高度、拥挤度与模型体量。

只读，不改任何 VMF/BSP。输出 reports/aesthetic_audit_20261124.json。
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from plan_round7 import BSP, find_floor, model_hull

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "aesthetic_audit_20261124.json"

MAPS = [
    ("skyscraper_c1", ROOT / "maps" / "campaign" / "skyscraper_c1.vmf", ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"),
    ("skyscraper_c2", ROOT / "maps" / "campaign" / "skyscraper_c2.vmf", ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"),
    ("skyscraper_c3", ROOT / "maps" / "campaign" / "skyscraper_c3.vmf", ROOT / "maps" / "campaign" / "skyscraper_c3.bsp"),
    ("metro_c1", ROOT / "maps" / "campaign" / "metro_c1.vmf", ROOT / "maps" / "campaign" / "metro_c1.bsp"),
    ("metro_c2", ROOT / "maps" / "campaign" / "metro_c2.vmf", ROOT / "maps" / "campaign" / "metro_c2.bsp"),
    ("metro_c3", ROOT / "maps" / "campaign" / "metro_c3.vmf", ROOT / "maps" / "campaign" / "metro_c3.bsp"),
    ("maze_alone", ROOT / "maps" / "maze_alone.vmf", ROOT / "maps" / "maze_alone.bsp"),
    ("island_c1", ROOT / "maps" / "campaign" / "island_c1.vmf", ROOT / "maps" / "campaign" / "island_c1.bsp"),
    ("island_c2", ROOT / "maps" / "campaign" / "island_c2.vmf", ROOT / "maps" / "campaign" / "island_c2.bsp"),
    ("island_c3", ROOT / "maps" / "campaign" / "island_c3.vmf", ROOT / "maps" / "campaign" / "island_c3.bsp"),
    ("wheat_c1", Path(r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf"), ROOT / "maps" / "campaign" / "wheat_c1.bsp"),
]

BLOCK_RE = re.compile(r"\{[^{}]*\}", re.S)


def kv(block: str, key: str) -> str:
    m = re.search(r'"' + re.escape(key) + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else ""


def main() -> int:
    rows = []
    for map_name, vmf_path, bsp_path in MAPS:
        vmf = vmf_path.read_text(encoding="utf-8", errors="replace")
        bsp = BSP(bsp_path)
        for m in BLOCK_RE.finditer(vmf):
            block = m.group(0)
            target = kv(block, "targetname")
            if "detail" not in target:
                continue
            model = kv(block, "model")
            try:
                x, y, z = [float(v) for v in kv(block, "origin").split()[:3]]
                yaw = float((kv(block, "angles").split() + ["0", "0", "0"])[1])
            except Exception:
                continue
            try:
                hmin, hmax = model_hull(model)
                base = z + hmin[2]
                height = hmax[2] - hmin[2]
            except Exception:
                base = None
                height = None
            floor = find_floor(bsp, x, y, z + 260, z - 10) if base is not None else None
            floor_z = floor[0] if floor else None
            gap = round(base - floor_z, 2) if base is not None and floor_z is not None else None
            rows.append({
                "map": map_name,
                "target": target,
                "model": model,
                "x": x,
                "y": y,
                "z": z,
                "yaw": yaw,
                "base_z": round(base, 2) if base is not None else None,
                "floor_z": round(floor_z, 2) if floor_z is not None else None,
                "gap": gap,
                "height": round(height, 2) if height is not None else None,
                "floor_mat": floor[1] if floor else None,
                "nearest_dist": None,
                "nearest_target": None,
                "cluster_250": 0,
            })

    # 同图内最近 detail 与 250 单位内聚集数，用来判断视觉拥挤。
    by_map = {}
    for r in rows:
        by_map.setdefault(r["map"], []).append(r)
    for map_name, group in by_map.items():
        for r in group:
            nearest = None
            cluster = 0
            for q in group:
                if q is r:
                    continue
                d = math.hypot(r["x"] - q["x"], r["y"] - q["y"])
                if d <= 250:
                    cluster += 1
                if abs((r["z"] or 0) - (q["z"] or 0)) > 120:
                    continue
                if nearest is None or d < nearest[0]:
                    nearest = (d, q["target"])
            r["cluster_250"] = cluster
            if nearest:
                r["nearest_dist"] = round(nearest[0], 1)
                r["nearest_target"] = nearest[1]

    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"total={len(rows)}")
    print("\n== 离地 > 5 的细节 ==")
    for r in sorted([x for x in rows if x["gap"] is not None and x["gap"] > 5], key=lambda x: -x["gap"]):
        print(f"{r['map']:14s} {r['target']:26s} gap={r['gap']:8.1f} floor={r['floor_z']} z={r['z']} {r['model']}")

    print("\n== 每图 250 单位内最拥挤 top ==")
    for map_name, group in by_map.items():
        top = sorted(group, key=lambda x: -x["cluster_250"])[:4]
        print(map_name, [(x["target"], x["cluster_250"], x["nearest_dist"]) for x in top])

    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
