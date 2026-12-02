# -*- coding: utf-8 -*-
"""第三十三批：把候选探针结果写成安装计划。

只读候选 JSON，写入 plan；不改 VMF/BSP。
终选：m2 候车沙发椅、m3 失物矮桌、maze 塑料火烈鸟、i2 营地洗漱盆。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAND = ROOT / "reports" / "all_maps_detail_round33_candidates_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_plan_round33_20261123.json"

# 终选坐标与两套机位：环境机位交代场景，细节机位看清主体。
CHOICES = {
    "metro_c2": {
        "target": "m2_detail_sofa",
        "x": -2000.0,
        "y": 350.0,
        "yaw": 90,
        "camera": {"pos": "-2000 500 -610", "pitch": 18, "yaw": 270},
        "camera2": {"pos": "-2000 470 -625", "pitch": 15, "yaw": 270},
        "note": "站台长椅北侧约130，补一只候车沙发椅并朝向站台，给候车区补一个休息位；不挡长椅与行李车。",
    },
    "metro_c3": {
        "target": "m3_detail_lowtable",
        "x": -2370.0,
        "y": 420.0,
        "yaw": 0,
        "camera": {"pos": "-2150 480 -610", "pitch": 18, "yaw": 180},
        "camera2": {"pos": "-2240 420 -620", "pitch": 20, "yaw": 180},
        "note": "失物柜与行李堆之间补一张矮桌，做失物登记/整理台；桌面低，细节机位压低并俯拍。",
    },
    "maze_alone": {
        "target": "maze_detail_flamingo",
        "x": 2100.0,
        "y": 2110.0,
        "yaw": 180,
        "camera": {"pos": "1950 1900 60", "pitch": 18, "yaw": 70},
        "camera2": {"pos": "1980 2020 55", "pitch": 12, "yaw": 37},
        "note": "广场购物车与消防栓之间补一只遗落塑料火烈鸟，做街区生活残迹；火烈鸟高约1.4米，环境图可读。",
    },
    "island_c2": {
        "target": "i2_detail_washbasin",
        "x": -1660.0,
        "y": -2160.0,
        "yaw": 0,
        "camera": {"pos": "-1550 -2250 1275", "pitch": 18, "yaw": 140},
        "camera2": {"pos": "-1560 -2240 1265", "pitch": 20, "yaw": 141},
        "note": "营地睡袋与油桶之间补一只塑料洗漱盆，做露营生活痕迹；盆体低矮，细节机位俯拍。",
    },
}


def main() -> int:
    cand = json.loads(CAND.read_text(encoding="utf-8"))
    maps = {}
    for map_name, choice in CHOICES.items():
        key = f"{map_name}:{choice['target']}"
        block = cand[key]
        match = None
        for item in block["top"]:
            if abs(item["x"] - choice["x"]) < 0.1 and abs(item["y"] - choice["y"]) < 0.1:
                match = item
                break
        if match is None:
            raise RuntimeError(f"{key} 终选坐标不在候选前 16 内，先复核探针")

        vmf = ROOT / "maps" / "campaign" / f"{map_name}.vmf"
        bsp = ROOT / "maps" / "campaign" / f"{map_name}.bsp"
        if map_name == "maze_alone":
            vmf = ROOT / "maps" / "maze_alone.vmf"
            bsp = ROOT / "maps" / "maze_alone.bsp"

        maps[map_name] = {
            "vmf": str(vmf),
            "bsp": str(bsp),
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
        print(f"{map_name:12s} {choice['target']:24s} z={match['z']} nearest={match['nearest_dist']} {match['nearest_model']}")

    plan = {
        "batch": 33,
        "date": "2026-11-23",
        "theme": "站台休息角、广场遗落火烈鸟、营地洗漱盆",
        "notes": "只改 ENTITIES lump，不重编译；四件均为 prop_dynamic_override / solid=0 / 纯视觉。",
        "maps": maps,
    }
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
