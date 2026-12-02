# -*- coding: utf-8 -*-
"""第十七批计划：城市喷泉 + 高楼广场长椅 + 海岛营地火烈鸟 + 农场厕所。只改 ENTITIES。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "all_maps_detail_plan_round17_20261123.json"

PLAN = {
    "generated_at": "2026-11-23T05:30:00+08:00",
    "round": 17,
    "scope": "城市广场喷泉 + 高楼广场长椅 + 海岛营地草坪火烈鸟 + 农场厕所；只改 ENTITIES",
    "maps": {
        "skyscraper_c3": {
            "vmf": str(ROOT / "maps" / "campaign" / "skyscraper_c3.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "skyscraper_c3.bsp"),
            "add": [{
                "target": "c3_detail_fountain",
                "model": "models/props_urban/fountain001.mdl",
                "x": 1410, "y": 2050, "z": 381.5, "yaw": 0,
                "classname": "prop_dynamic_override",
                "note": "广场中央偏西、行李箱西侧 150.0；直径约 198 的干涸喷泉，做广场地标",
            }],
        },
        "skyscraper_c1": {
            "vmf": str(ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"),
            "add": [{
                "target": "c1_detail_bench",
                "model": "models/props_urban/bench002.mdl",
                "x": -2200, "y": -2290, "z": 597.35, "yaw": 0,
                "classname": "prop_dynamic_override",
                "note": "高楼广场垃圾堆西北侧约 148.7；金属木条长椅，补广场休息位",
            }],
        },
        "island_c1": {
            "vmf": str(ROOT / "maps" / "campaign" / "island_c1.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "island_c1.bsp"),
            "add": [{
                "target": "i1_detail_flamingo",
                "model": "models/props_urban/plastic_flamingo001.mdl",
                "x": 1110, "y": 140, "z": 684.2, "yaw": 45,
                "classname": "prop_dynamic_override",
                "note": "营地西侧草坡、睡袋西侧 150.0；粉色草坪火烈鸟，营地生活痕迹",
            }],
        },
        "wheat_c1": {
            "vmf": r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf",
            "bsp": str(ROOT / "maps" / "campaign" / "wheat_c1.bsp"),
            "add": [{
                "target": "wheat_detail_outhouse",
                "model": "models/props_urban/outhouse002.mdl",
                "x": 1940, "y": 2660, "z": 519.8, "yaw": 90,
                "classname": "prop_dynamic_override",
                "note": "白谷仓西侧、油泵东侧 150.0；木制农场旱厕，补农场生活设施",
            }],
        },
    },
}

OUT.write_text(json.dumps(PLAN, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[WRITE] {OUT}")
