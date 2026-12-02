# -*- coding: utf-8 -*-
"""把第七批手选点整理成安装计划。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
HARNESS = Path(r"C:\Users\<user>\Documents\agent-workspace")
POINTS = ROOT / "reports" / "all_maps_detail_round7_points_20261122.json"
OUT = ROOT / "reports" / "all_maps_detail_plan_round7_20261122.json"

VMF = {
    "skyscraper_c1": ROOT / "maps/campaign/skyscraper_c1.vmf",
    "skyscraper_c2": ROOT / "maps/campaign/skyscraper_c2.vmf",
    "skyscraper_c3": ROOT / "maps/campaign/skyscraper_c3.vmf",
    "metro_c1": ROOT / "maps/campaign/metro_c1.vmf",
    "metro_c2": ROOT / "maps/campaign/metro_c2.vmf",
    "metro_c3": ROOT / "maps/campaign/metro_c3.vmf",
    "maze_alone": ROOT / "maps/maze_alone.vmf",
    "island_c1": ROOT / "maps/campaign/island_c1.vmf",
    "island_c2": ROOT / "maps/campaign/island_c2.vmf",
    "island_c3": ROOT / "maps/campaign/island_c3.vmf",
    "wheat_c1": HARNESS / "maps/campaign/wheat_c1.vmf",
}
BSP = {
    "skyscraper_c1": ROOT / "maps/campaign/skyscraper_c1.bsp",
    "skyscraper_c2": ROOT / "maps/campaign/skyscraper_c2.bsp",
    "skyscraper_c3": ROOT / "maps/campaign/skyscraper_c3.bsp",
    "metro_c1": ROOT / "maps/campaign/metro_c1.bsp",
    "metro_c2": ROOT / "maps/campaign/metro_c2.bsp",
    "metro_c3": ROOT / "maps/campaign/metro_c3.bsp",
    "maze_alone": ROOT / "maps/maze_alone.bsp",
    "island_c1": ROOT / "maps/campaign/island_c1.bsp",
    "island_c2": ROOT / "maps/campaign/island_c2.bsp",
    "island_c3": ROOT / "maps/campaign/island_c3.bsp",
    "wheat_c1": ROOT / "maps/campaign/wheat_c1.bsp",
}


def main() -> int:
    src = json.loads(POINTS.read_text(encoding="utf-8"))
    maps = {}
    for p in src["points"]:
        cfg = maps.setdefault(p["map"], {
            "vmf": str(VMF[p["map"]]),
            "bsp": str(BSP[p["map"]]),
            "add": [],
        })
        cfg["add"].append({
            "target": p["target"],
            "model": p["model"],
            "x": p["x"],
            "y": p["y"],
            "z": p["z"],
            "yaw": p["yaw"],
            "classname": "prop_dynamic_override",
            "note": f"贴地 {p['floor_mat']}，离最近道具 {p['nearest_dist']}，同图新件间距 {p['new_dist']}",
        })
    plan = {
        "generated_at": "2026-11-22T22:35:00+08:00",
        "round": 7,
        "scope": "每张图补 2 件成组生活/施工道具；只改 ENTITIES，不改几何/PVS/nav/碰撞",
        "source_points": str(POINTS),
        "maps": maps,
    }
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    total = sum(len(v["add"]) for v in maps.values())
    print(f"[WRITE] {OUT} maps={len(maps)} props={total}")
    for name, cfg in maps.items():
        print(f"  {name}: " + ", ".join(a["target"] for a in cfg["add"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
