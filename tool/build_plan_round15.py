# -*- coding: utf-8 -*-
"""第十五批计划：海岛营地睡眠区 + 麦田拖拉机。只改 ENTITIES。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "all_maps_detail_plan_round15_20261123.json"

PLAN = {
    "generated_at": "2026-11-23T12:00:00+08:00",
    "round": 15,
    "scope": "海岛营地睡眠区：c1 绿色睡袋、c2 蓝色睡袋、c3 第二只蓝色睡袋；麦田谷仓旁拖拉机；只改 ENTITIES",
    "maps": {
        "island_c1": {
            "vmf": str(ROOT / "maps" / "campaign" / "island_c1.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "island_c1.bsp"),
            "add": [{
                "target": "i1_detail_sleeping_bag",
                "model": "models/props_equipment/sleeping_bag1.mdl",
                "x": 1230, "y": 50, "z": 706.4, "yaw": 50,
                "classname": "prop_dynamic_override",
                "note": "营地营火西南侧，离营火 150；幸存者的绿色睡袋",
            }],
        },
        "island_c2": {
            "vmf": str(ROOT / "maps" / "campaign" / "island_c2.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "island_c2.bsp"),
            "add": [{
                "target": "i2_detail_sleeping_bag",
                "model": "models/props_equipment/sleeping_bag2.mdl",
                "x": -1600, "y": -2050, "z": 1215.9, "yaw": 30,
                "classname": "prop_dynamic_override",
                "note": "营地南侧，离垃圾堆 150；幸存者的蓝色睡袋",
            }],
        },
        "island_c3": {
            "vmf": str(ROOT / "maps" / "campaign" / "island_c3.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "island_c3.bsp"),
            "add": [{
                "target": "i3_detail_sleeping_bag2",
                "model": "models/props_equipment/sleeping_bag2.mdl",
                "x": 2290, "y": 1650, "z": 848.0, "yaw": 115,
                "classname": "prop_dynamic_override",
                "note": "营地东侧，离塑料椅 150；与原有绿睡袋配成两只",
            }],
        },
        "wheat_c1": {
            "vmf": str(ROOT.parent / "maps" / "campaign" / "wheat_c1.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "wheat_c1.bsp"),
            "add": [{
                "target": "wheat_detail_tractor",
                "model": "models/props_vehicles/tractor.mdl",
                "x": 1700, "y": 2660, "z": 521.5, "yaw": 0,
                "classname": "prop_dynamic_override",
                "note": "谷仓与草垛之间，离睡袋 150；停在草地上的农场拖拉机",
            }],
        },
    },
}

OUT.write_text(json.dumps(PLAN, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[WRITE] {OUT}")
