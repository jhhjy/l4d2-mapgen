# -*- coding: utf-8 -*-
"""第十九批计划：地铁站台候车家具 + 迷宫花坛。只改 ENTITIES。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "all_maps_detail_plan_round19_20261123.json"

PLAN = {
    "generated_at": "2026-11-23T06:45:00+08:00",
    "round": 19,
    "scope": "地铁站台座椅/商业亭/机场电话亭 + 迷宫方形花坛；只改 ENTITIES",
    "maps": {
        "metro_c1": {
            "vmf": str(ROOT / "maps" / "campaign" / "metro_c1.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "metro_c1.bsp"),
            "add": [{
                "target": "m1_detail_bench_indoor",
                "model": "models/props_trainstation/bench_indoor001a.mdl",
                "x": -1300, "y": -1100, "z": -651.61, "yaw": 90,
                "classname": "prop_dynamic_override",
                "note": "站台上层混凝土地面、木箱西侧约 150；站台座椅补候车区",
            }],
        },
        "metro_c2": {
            "vmf": str(ROOT / "maps" / "campaign" / "metro_c2.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "metro_c2.bsp"),
            "add": [{
                "target": "m2_detail_kiosk",
                "model": "models/props_mall/mall_kiosk.mdl",
                "x": -2210, "y": 220, "z": -671.2, "yaw": 90,
                "classname": "prop_dynamic_override",
                "note": "站台开阔区、原站台长椅东侧约 160；封闭商业亭补站台服务点",
            }],
        },
        "metro_c3": {
            "vmf": str(ROOT / "maps" / "campaign" / "metro_c3.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "metro_c3.bsp"),
            "add": [{
                "target": "m3_detail_phonebooth",
                "model": "models/props_unique/airport/phone_booth_airport.mdl",
                "x": -2450, "y": 380, "z": -670.503, "yaw": 0,
                "classname": "prop_dynamic_override",
                "note": "站台东段混凝土地面、原站台长椅西侧约 150；机场式独立电话亭",
            }],
        },
        "maze_alone": {
            "vmf": str(ROOT / "maps" / "maze_alone.vmf"),
            "bsp": str(ROOT / "maps" / "maze_alone.bsp"),
            "add": [{
                "target": "maze_detail_bench",
                "model": "models/props_urban/bench001.mdl",
                "x": 1950, "y": 2400, "z": 1.5, "yaw": 0,
                "classname": "prop_dynamic_override",
                "note": "广场东南角混凝土地面、垃圾堆北侧约 150；黑色街边长椅补休息角",
            }],
        },
    },
}

OUT.write_text(json.dumps(PLAN, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[WRITE] {OUT}")
