# -*- coding: utf-8 -*-
"""第十四批计划：城市撤离遗留行李。只改 ENTITIES。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "all_maps_detail_plan_round14_20261123.json"

PLAN = {
    "generated_at": "2026-11-23T04:00:00+08:00",
    "round": 14,
    "scope": "城市撤离遗留物：高楼 c1/c2/c3 各 1 件行李箱，地铁 c1 1 堆遗留行李；只改 ENTITIES",
    "maps": {
        "skyscraper_c1": {
            "vmf": str(ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"),
            "add": [{
                "target": "c1_detail_luggage",
                "model": "models/props_unique/airport/luggage1.mdl",
                "x": -1990, "y": -1780, "z": 595.5, "yaw": 38,
                "classname": "prop_dynamic_override",
                "note": "广场出租车旁，离出租车 150；撤离时丢下的行李箱",
            }],
        },
        "skyscraper_c2": {
            "vmf": str(ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"),
            "add": [{
                "target": "c2_detail_luggage",
                "model": "models/props_unique/airport/luggage2.mdl",
                "x": 1730, "y": 2380, "z": 358.5, "yaw": 55,
                "classname": "prop_dynamic_override",
                "note": "广场北侧、施工桶旁，离桶 150；撤离行李",
            }],
        },
        "skyscraper_c3": {
            "vmf": str(ROOT / "maps" / "campaign" / "skyscraper_c3.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "skyscraper_c3.bsp"),
            "add": [{
                "target": "c3_detail_luggage",
                "model": "models/props_unique/airport/luggage4.mdl",
                "x": 1530, "y": 2140, "z": 381.5, "yaw": 25,
                "classname": "prop_dynamic_override",
                "note": "广场东南侧、垃圾箱旁，离垃圾箱 150；撤离行李",
            }],
        },
        "metro_c1": {
            "vmf": str(ROOT / "maps" / "campaign" / "metro_c1.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "metro_c1.bsp"),
            "add": [{
                "target": "m1_detail_luggage_pile",
                "model": "models/props_unique/airport/luggage_pile1.mdl",
                "x": -1010, "y": -1480, "z": -663.0, "yaw": 35,
                "classname": "prop_dynamic_override",
                "note": "站台旁、报纸堆附近，离报纸堆 150；撤离人群遗留的行李堆",
            }],
        },
    },
}

OUT.write_text(json.dumps(PLAN, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[WRITE] {OUT}")
