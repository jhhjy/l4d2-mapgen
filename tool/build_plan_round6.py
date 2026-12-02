# -*- coding: utf-8 -*-
"""生成第六批安装计划：低密度 7 图、8 个纯视觉小件。

读取手选点校验结果，合并 VMF/BSP 路径与 yaw，输出安装脚本可直接吃的 JSON。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
POINTS = ROOT / "reports" / "all_maps_detail_round6_points_20261122.json"
OUT = ROOT / "reports" / "all_maps_detail_plan_round6_20261122.json"

# 每张图的 VMF/BSP 与新增实体；坐标来自 points JSON。
MAPS = {
    "skyscraper_c1": {
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c1.vmf",
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
        "points": [("skyscraper_c1", "c1_detail_pallet", 38)],
    },
    "skyscraper_c2": {
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c2.vmf",
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
        "points": [("skyscraper_c2", "c2_detail_pallet", 17)],
    },
    "skyscraper_c3": {
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c3.vmf",
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
        "points": [("skyscraper_c3", "c3_detail_tire", 0)],
    },
    "island_c1": {
        "vmf": ROOT / "maps" / "campaign" / "island_c1.vmf",
        "bsp": ROOT / "maps" / "campaign" / "island_c1.bsp",
        "points": [("island_c1", "i1_detail_tire", 0)],
    },
    "island_c2": {
        "vmf": ROOT / "maps" / "campaign" / "island_c2.vmf",
        "bsp": ROOT / "maps" / "campaign" / "island_c2.bsp",
        "points": [("island_c2", "i2_detail_trash", 73)],
    },
    "island_c3": {
        "vmf": ROOT / "maps" / "campaign" / "island_c3.vmf",
        "bsp": ROOT / "maps" / "campaign" / "island_c3.bsp",
        "points": [("island_c3", "i3_detail_pallet", 28)],
    },
    "wheat_c1": {
        "vmf": Path(r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf"),
        "bsp": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
        "points": [
            ("wheat_c1", "wheat_detail_tire", 0),
            ("wheat_c1_hay2", "wheat_detail_hay2", 62),
        ],
    },
}


def main() -> int:
    points = json.loads(POINTS.read_text(encoding="utf-8"))
    out = {"round": 6, "maps": {}}
    for map_name, cfg in MAPS.items():
        adds = []
        for point_key, target, yaw in cfg["points"]:
            p = points[point_key]
            adds.append({
                "target": target,
                "classname": "prop_dynamic_override",
                "model": p["model"],
                "x": p["x"],
                "y": p["y"],
                "z": p["z"],
                "yaw": yaw,
                "floor_z": p["floor_z"],
                "floor_mat": p["floor_mat"],
                "nearest_dist": p["nearest_dist"],
            })
        out["maps"][map_name] = {
            "vmf": str(cfg["vmf"]),
            "bsp": str(cfg["bsp"]),
            "add": adds,
        }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    for name, cfg in out["maps"].items():
        print(f"{name}: " + ", ".join(f"{a['target']}@{a['x']},{a['y']},{a['z']}" for a in cfg["add"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
