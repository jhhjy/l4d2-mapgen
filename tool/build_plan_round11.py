# -*- coding: utf-8 -*-
"""第十一批正式计划：海岛三关营地补齐。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PLAN = {
    "generated_at": "2026-11-23T01:25:00+08:00",
    "round": 11,
    "maps": {
        "island_c1": {
            "vmf": str(ROOT / "maps" / "campaign" / "island_c1.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "island_c1.bsp"),
            "add": [
                {
                    "target": "i1_detail_icechest",
                    "model": "models/props_urban/plastic_icechest001.mdl",
                    "x": 1350,
                    "y": 340,
                    "z": 675.850,
                    "yaw": 30,
                    "classname": "prop_dynamic_override",
                    "note": "营地烧烤架/野餐桌西南侧，补一个冰桶；离烤架约 149；barrel_fire 无火焰已弃用",
                }
            ],
        },
        "island_c2": {
            "vmf": str(ROOT / "maps" / "campaign" / "island_c2.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "island_c2.bsp"),
            "add": [
                {
                    "target": "i2_detail_picnic2",
                    "model": "models/props_interiors/table_picnic.mdl",
                    "x": -1510,
                    "y": -1770,
                    "z": 1203.401,
                    "yaw": 20,
                    "classname": "prop_dynamic_override",
                    "note": "营地火桶/塑料椅东侧，补第二张野餐桌；离椅约 150",
                }
            ],
        },
        "island_c3": {
            "vmf": str(ROOT / "maps" / "campaign" / "island_c3.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "island_c3.bsp"),
            "add": [
                {
                    "target": "i3_detail_picnic",
                    "model": "models/props_interiors/table_picnic.mdl",
                    "x": 1970,
                    "y": 1530,
                    "z": 839.014,
                    "yaw": 20,
                    "classname": "prop_dynamic_override",
                    "note": "营地火桶/塑料椅北侧，补野餐桌；离椅约 150",
                }
            ],
        },
    },
}
out = ROOT / "reports" / "all_maps_detail_plan_round11_20261123.json"
out.write_text(json.dumps(PLAN, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out)
