# -*- coding: utf-8 -*-
"""第二十批计划：地铁站台候车角落 + 迷宫废弃购物车。只改 ENTITIES。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "all_maps_detail_plan_round20_20261123.json"

PLAN = {
    "generated_at": "2026-11-23T07:55:00+08:00",
    "round": 20,
    "scope": "地铁站台候车角落 + 迷宫广场废弃购物车；只改 ENTITIES",
    "maps": {
        "metro_c1": {
            "vmf": str(ROOT / "maps" / "campaign" / "metro_c1.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "metro_c1.bsp"),
            "add": [{
                "target": "m1_detail_lobbychair",
                "model": "models/props_interiors/chairlobby01.mdl",
                "x": -1280, "y": -950, "z": -669.458, "yaw": 35,
                "classname": "prop_dynamic_override",
                "note": "站台上层混凝土地面、蓝色站台座椅西北约 150；候车角落单人扶手椅",
            }],
        },
        "metro_c2": {
            "vmf": str(ROOT / "maps" / "campaign" / "metro_c2.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "metro_c2.bsp"),
            "add": [{
                "target": "m2_detail_streetbin",
                "model": "models/props_street/trashbin01.mdl",
                "x": -2210, "y": 350, "z": -669.721, "yaw": 0,
                "classname": "prop_dynamic_override",
                "note": "封闭商业亭北侧约 130；站台边黑色立式垃圾桶",
            }],
        },
        "metro_c3": {
            "vmf": str(ROOT / "maps" / "campaign" / "metro_c3.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / "metro_c3.bsp"),
            "add": [{
                "target": "m3_detail_luggage3",
                "model": "models/props_unique/airport/luggage3.mdl",
                "x": -2300, "y": 380, "z": -668.535, "yaw": 70,
                "classname": "prop_dynamic_override",
                "note": "机场电话亭东侧约 150；单只斜放滚轮行李箱",
            }],
        },
        "maze_alone": {
            "vmf": str(ROOT / "maps" / "maze_alone.vmf"),
            "bsp": str(ROOT / "maps" / "maze_alone.bsp"),
            "add": [{
                "target": "maze_detail_cart",
                "model": "models/props_urban/shopping_cart001.mdl",
                "x": 2100, "y": 2250, "z": 2.35, "yaw": 20,
                "classname": "prop_dynamic_override",
                "note": "广场东南角、垃圾堆北侧约 150；废弃购物车补街角生活痕迹",
            }],
        },
    },
}

OUT.write_text(json.dumps(PLAN, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[WRITE] {OUT}")
