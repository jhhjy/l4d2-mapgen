# -*- coding: utf-8 -*-
"""第十六批计划：城市广场电话亭/报刊箱 + 麦田草垛/油泵。只改 ENTITIES。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "all_maps_detail_plan_round16_20261123.json"

PLAN = {
    "generated_at": "2026-11-23T12:25:00+08:00",
    "round": 16,
    "scope": "城市广场服务件 + 麦田农场补给区：c1 电话亭、c2 报刊箱、wheat 草垛/油泵；只改 ENTITIES",
    "maps": {
        "skyscraper_c1": {
            "vmf": str(ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"),
            "add": [{
                "target": "c1_detail_phone_booth",
                "model": "models/props_equipment/phone_booth.mdl",
                "x": -2030, "y": -2240, "z": 597.623, "yaw": 0,
                "classname": "prop_dynamic_override",
                "note": "广场南侧、垃圾堆外缘，离垃圾堆 150.0；街角公共电话亭",
            }],
        },
        "skyscraper_c2": {
            "vmf": str(ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"),
            "add": [{
                "target": "c2_detail_newspaper2",
                "model": "models/props_street/newspaper_dispensers.mdl",
                "x": 1580, "y": 2380, "z": 378.318, "yaw": 90,
                "classname": "prop_dynamic_override",
                "note": "广场西侧、行李箱西边 150.0；四台并排报刊箱",
            }],
        },
        "wheat_c1": {
            "vmf": r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf",
            "bsp": str(ROOT / "maps" / "campaign" / "wheat_c1.bsp"),
            "add": [
                {
                    "target": "wheat_detail_haystack",
                    "model": "models/props/de_inferno/hay_bail_stack.mdl",
                    "x": 1700, "y": 2510, "z": 521.152, "yaw": 0,
                    "classname": "prop_dynamic_override",
                    "note": "拖拉机北侧 150.0；方形草垛堆，补麦田草料区",
                },
                {
                    "target": "wheat_detail_gas_pump",
                    "model": "models/props_equipment/gas_pump.mdl",
                    "x": 1820, "y": 2570, "z": 519.755, "yaw": 180,
                    "classname": "prop_dynamic_override",
                    "note": "拖拉机东北侧约 170、草垛东侧约 137；老式农用油泵",
                },
            ],
        },
    },
}

OUT.write_text(json.dumps(PLAN, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[WRITE] {OUT}")
