# -*- coding: utf-8 -*-
"""第十八批计划：地铁站台自动售货机/报刊箱 + 迷宫垃圾桶 + 海岛路边轮胎。只改 ENTITIES。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "all_maps_detail_plan_round18_20261123.json"

PLAN = {
    "generated_at": "2026-11-23T05:55:00+08:00",
    "round": 18,
    "scope": "地铁站台自动售货机/报刊箱 + 迷宫垃圾桶 + 海岛路边轮胎；只改 ENTITIES",
    "maps": {
        "metro_c2": {
            "vmf": str(ROOT / "maps" / "campaign" / "metro_c2.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "metro_c2.bsp"),
            "add": [{
                "target": "m2_detail_vending",
                "model": "models/props_office/vending_machine01.mdl",
                "x": -3000, "y": 410, "z": -670.5, "yaw": 225,
                "classname": "prop_dynamic_override",
                "note": "地铁站台西侧、施工桶西南约 181.1；自动售货机，补站台补给点",
            }],
        },
        "metro_c3": {
            "vmf": str(ROOT / "maps" / "campaign" / "metro_c3.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "metro_c3.bsp"),
            "add": [{
                "target": "m3_detail_newspaper",
                "model": "models/props_street/newspaper_dispensers.mdl",
                "x": -2820, "y": 560, "z": -669.7, "yaw": 90,
                "classname": "prop_dynamic_override",
                "note": "站台西侧地面、油桶东北约 148.7；四台报刊箱，补候车阅读件",
            }],
        },
        "maze_alone": {
            "vmf": str(ROOT / "maps" / "maze_alone.vmf"),
            "bsp": str(ROOT / "maps" / "maze_alone.bsp"),
            "add": [{
                "target": "maze_detail_trashbin",
                "model": "models/props_junk/trashbin01a.mdl",
                "x": 1800, "y": 2440, "z": 22.4, "yaw": 0,
                "classname": "prop_dynamic_override",
                "note": "迷宫广场东南角、纸箱北侧约 150.0；金属垃圾桶，补转角生活件",
            }],
        },
        "island_c2": {
            "vmf": str(ROOT / "maps" / "campaign" / "island_c2.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "island_c2.bsp"),
            "add": [{
                "target": "i2_detail_tirestack",
                "model": "models/props/de_prodigy/tirestack3.mdl",
                "x": -2070, "y": -2140, "z": 1226.9, "yaw": 0,
                "classname": "prop_dynamic_override",
                "note": "营地对角土路、木托盘西南约 150.0；三只旧轮胎堆，补路边杂物",
            }],
        },
    },
}

OUT.write_text(json.dumps(PLAN, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[WRITE] {OUT}")
