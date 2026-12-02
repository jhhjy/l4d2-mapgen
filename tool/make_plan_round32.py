# -*- coding: utf-8 -*-
"""第三十二批：把候选探针结果写成安装计划。

只读候选 JSON，写入 plan；不改 VMF/BSP。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAND = ROOT / "reports" / "all_maps_detail_round32_candidates_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_plan_round32_20261123.json"

# 终选坐标与两套机位：环境机位负责交代场景，细节机位负责看清主体。
CHOICES = {
    "skyscraper_c1": {
        "target": "c1_detail_cafechair",
        "x": -2530.0,
        "y": -1955.0,
        "yaw": 180,
        "camera": {"pos": "-2400 -1660 650", "pitch": 18, "yaw": 246},
        "camera2": {"pos": "-2470 -1800 630", "pitch": 12, "yaw": 239},
        "note": "广场咖啡圆桌西侧约130，补一把餐椅并朝向圆桌，把露天咖啡座补成一组；不挡桌边动线。",
    },
    "skyscraper_c2": {
        "target": "c2_detail_waterjug",
        "x": 1510.0,
        "y": 1930.0,
        "yaw": 25,
        "camera": {"pos": "1330 1940 410", "pitch": 18, "yaw": 357},
        "camera2": {"pos": "1420 1900 425", "pitch": 15, "yaw": 18},
        "note": "废弃出租车西侧约120，补一只遗落塑料水壶，给撤离街角留一件生活物；从西侧拍，出租车作背景。",
    },
    "skyscraper_c3": {
        "target": "c3_detail_teddy",
        "x": 1290.0,
        "y": 2050.0,
        "yaw": 180,
        "camera": {"pos": "1150 2080 435", "pitch": 18, "yaw": 348},
        "camera2": {"pos": "1200 2050 425", "pitch": 15, "yaw": 0},
        "note": "广场喷泉西侧约120，补一只玩具熊并朝向镜头，做撤离时遗落的生活物；喷泉作背景。",
    },
    "metro_c1": {
        "target": "m1_detail_watercooler",
        "x": -1230.0,
        "y": -1140.0,
        "yaw": 0,
        "camera": {"pos": "-1300 -1370 -620", "pitch": 15, "yaw": 73},
        "camera2": {"pos": "-1250 -1210 -625", "pitch": 18, "yaw": 74},
        "note": "候车长椅东侧约81，补一台饮水机，给站台候车区补一处饮水点；从南侧拍，长椅在左。",
    },
}


def main() -> int:
    cand = json.loads(CAND.read_text(encoding="utf-8"))
    maps = {}
    for map_name, choice in CHOICES.items():
        key = f"{map_name}:{choice['target']}"
        block = cand[key]
        # 从候选表里核对终选坐标、模型与包围盒，防止手写坐标和探针脱节。
        match = None
        for item in block["top"]:
            if abs(item["x"] - choice["x"]) < 0.1 and abs(item["y"] - choice["y"]) < 0.1:
                match = item
                break
        if match is None:
            raise RuntimeError(f"{key} 终选坐标不在候选前 12 内，先复核探针")
        maps[map_name] = {
            "vmf": str(ROOT / "maps" / "campaign" / f"{map_name}.vmf"),
            "bsp": str(ROOT / "maps" / "campaign" / f"{map_name}.bsp"),
            "camera": choice["camera"],
            "camera2": choice["camera2"],
            "add": [{
                "target": choice["target"],
                "classname": "prop_dynamic_override",
                "model": block["model"],
                "x": choice["x"],
                "y": choice["y"],
                "z": match["z"],
                "yaw": choice["yaw"],
                "note": choice["note"],
            }],
        }
        print(f"{map_name:15s} {choice['target']:24s} z={match['z']} nearest={match['nearest_dist']} {match['nearest_model']}")

    plan = {
        "batch": 32,
        "date": "2026-11-23",
        "theme": "城市日常遗留物：咖啡座、水壶、玩具熊、站台饮水机",
        "notes": "只改 ENTITIES lump，不重编译；四件均为 prop_dynamic_override / solid=0 / 纯视觉。",
        "maps": maps,
    }
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
