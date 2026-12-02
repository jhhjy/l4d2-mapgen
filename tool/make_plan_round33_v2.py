# -*- coding: utf-8 -*-
"""第三十三批 v2：m3 矮桌因巨柱遮挡废弃，第四件改为 island_c3 烧烤工具桶。

读主候选表与 i3 候选表，写最终安装计划；不改 VMF/BSP。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAND = ROOT / "reports" / "all_maps_detail_round33_candidates_20261123.json"
CAND_I3 = ROOT / "reports" / "all_maps_detail_round33_i3_candidates_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_plan_round33_20261123.json"

CHOICES = {
    "metro_c2": {
        "cand_file": "main",
        "target": "m2_detail_sofa",
        "x": -2000.0,
        "y": 350.0,
        "yaw": 90,
        "camera": {"pos": "-1945 500 -610", "pitch": 18, "yaw": 270},
        "camera2": {"pos": "-1945 420 -660", "pitch": 20, "yaw": 245},
        "note": "站台长椅北侧约130，补一只候车沙发椅并朝向站台，给候车区补一个休息位；机位放在走廊中线，避开贴墙黑面。",
    },
    "maze_alone": {
        "cand_file": "main",
        "target": "maze_detail_flamingo",
        "x": 2100.0,
        "y": 2110.0,
        "yaw": 180,
        "camera": {"pos": "1950 1900 60", "pitch": 18, "yaw": 70},
        "camera2": {"pos": "1980 2020 55", "pitch": 12, "yaw": 37},
        "note": "广场购物车与消防栓之间补一只遗落塑料火烈鸟，做街区生活残迹；火烈鸟高约1.4米，环境图可读。",
    },
    "island_c2": {
        "cand_file": "main",
        "target": "i2_detail_washbasin",
        "x": -1660.0,
        "y": -2160.0,
        "yaw": 0,
        "camera": {"pos": "-1450 -2150 1275", "pitch": 18, "yaw": 183},
        "camera2": {"pos": "-1660 -2050 1230", "pitch": 34, "yaw": 270},
        "note": "营地睡袋与油桶之间补一只塑料洗漱盆，做露营生活痕迹；机位从东侧避开原前景水泥块。",
    },
    "island_c3": {
        "cand_file": "i3",
        "target": "i3_detail_toolbucket",
        "x": 1860.0,
        "y": 1610.0,
        "z": 842.93,
        "yaw": 0,
        "camera": {"pos": "1680 1610 930", "pitch": 18, "yaw": 0},
        "camera2": {"pos": "1750 1610 890", "pitch": 32, "yaw": 0},
        "note": "营地低处冰桶西侧约64，补一只翻倒的工具桶；镜头从西向东，冰桶、野餐桌与塑料椅同框，避开警车。",
    },
}


def main() -> int:
    main_cand = json.loads(CAND.read_text(encoding="utf-8"))
    i3_cand = json.loads(CAND_I3.read_text(encoding="utf-8"))
    maps = {}
    for map_name, choice in CHOICES.items():
        source = i3_cand if choice["cand_file"] == "i3" else main_cand
        key = f"{map_name}:{choice['target']}"
        block = source[key]
        match = None
        for item in block["top"]:
            if abs(item["x"] - choice["x"]) < 0.1 and abs(item["y"] - choice["y"]) < 0.1:
                match = item
                break
        # 允许手探落点覆盖候选表（探针已核对地面/净空/LOS）
        z_value = choice.get("z", match["z"] if match else None)
        if z_value is None:
            raise RuntimeError(f"{key} 终选坐标不在候选表内，先复核探针")
        nearest_dist = match["nearest_dist"] if match else None
        nearest_model = match["nearest_model"] if match else None

        if map_name == "maze_alone":
            vmf = ROOT / "maps" / "maze_alone.vmf"
            bsp = ROOT / "maps" / "maze_alone.bsp"
        else:
            vmf = ROOT / "maps" / "campaign" / f"{map_name}.vmf"
            bsp = ROOT / "maps" / "campaign" / f"{map_name}.bsp"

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
                "z": z_value,
                "yaw": choice["yaw"],
                "note": choice["note"],
            }],
        }
        print(f"{map_name:12s} {choice['target']:24s} z={z_value} nearest={nearest_dist} {nearest_model}")

    plan = {
        "batch": 33,
        "date": "2026-11-23",
        "theme": "站台休息角、广场遗落火烈鸟、海岛营地洗漱盆与工具桶",
        "notes": "只改 ENTITIES lump，不重编译；四件均为 prop_dynamic_override / solid=0 / 纯视觉。m3 矮桌因巨柱遮挡废弃，第四件替换为 island_c3 工具桶。",
        "maps": maps,
    }
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
