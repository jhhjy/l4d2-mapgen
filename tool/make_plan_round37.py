# -*- coding: utf-8 -*-
"""第三十七批：读候选表写最终安装计划；不改 VMF/BSP。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAND = ROOT / "reports" / "all_maps_detail_round37_candidates_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_plan_round37_20261123.json"

CHOICES = {
    "skyscraper_c1": {
        "target": "c1_detail_sofa",
        "x": -1870.0,
        "y": -1730.0,
        "yaw": 45,
        "camera": {"pos": "-1650 -1650 650", "pitch": 18, "yaw": 225},
        "camera2": {"pos": "-1700 -1600 640", "pitch": 22, "yaw": 225},
        "note": "行李堆与邮筒之间约130，补一张废弃休息沙发，做旅客候车/看行李的休息角；机位从东北向西南拍，沙发、旅行箱、邮筒同框。",
    },
    "metro_c1": {
        "target": "m1_detail_sidetable",
        "x": -1370.0,
        "y": -1140.0,
        "yaw": 0,
        "camera": {"pos": "-1240 -1040 -650", "pitch": 18, "yaw": 200},
        "camera2": {"pos": "-1260 -1090 -650", "pitch": 22, "yaw": 200},
        "note": "候车长椅与红扶手椅之间约80，补一张方形边桌，给站台候车区加一处放行李/报纸的小桌；机位从东北向西南拍，边桌、长椅、红椅同框。",
    },
    "island_c1": {
        "target": "i1_detail_foldingtable",
        "x": 1560.0,
        "y": 400.0,
        "yaw": 0,
        "camera": {"pos": "1550 600 745", "pitch": 18, "yaw": 270},
        "camera2": {"pos": "1550 530 720", "pitch": 24, "yaw": 270},
        "note": "营地推车与丙烷罐之间约100，补一张折叠桌，做露营做饭、分餐的操作台；机位从北向南拍，折叠桌、推车、烧烤炉、丙烷罐同框。",
    },
    "wheat_c1": {
        "target": "wheat_detail_patio",
        "x": 2060.0,
        "y": 2660.0,
        "z": 520.5,
        "yaw": 0,
        "model": "models/props_interiors/table_picnic.mdl",
        "camera": {"pos": "2050 2900 580", "pitch": 18, "yaw": 270},
        "camera2": {"pos": "2050 2810 565", "pitch": 24, "yaw": 270},
        "note": "农场户外厕所东侧约120，补一张户外圆桌，做农舍门外的休息桌；机位从北向南拍，圆桌、厕所、油泵、干草垛同框。",
    },
}


def main() -> int:
    cand = json.loads(CAND.read_text(encoding="utf-8"))
    maps = {}
    for map_name, choice in CHOICES.items():
        key = f"{map_name}:{choice.get('cand_target', choice['target'])}"
        block = cand[key]
        match = None
        for item in block["top"]:
            if abs(item["x"] - choice["x"]) < 0.1 and abs(item["y"] - choice["y"]) < 0.1:
                match = item
                break
        z_value = choice.get("z", match["z"] if match else None)
        if z_value is None:
            raise RuntimeError(f"{key} 终选坐标不在候选表内，先复核探针")
        nearest_dist = match["nearest_dist"] if match else None
        nearest_model = match["nearest_model"] if match else None

        if map_name == "maze_alone":
            stem = ROOT / "maps" / "maze_alone"
        elif map_name == "wheat_c1":
            # 农场图的 VMF 在 harness 根目录，BSP 在工作区；沿用前几批的真实路径。
            vmf = Path(r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf")
            bsp = ROOT / "maps" / "campaign" / "wheat_c1.bsp"
        else:
            stem = ROOT / "maps" / "campaign" / map_name
            vmf = Path(f"{stem}.vmf")
            bsp = Path(f"{stem}.bsp")

        maps[map_name] = {
            "vmf": str(vmf),
            "bsp": str(bsp),
            "camera": choice["camera"],
            "camera2": choice["camera2"],
            "add": [{
                "target": choice["target"],
                "classname": "prop_dynamic_override",
                "model": choice.get("model", block["model"]),
                "x": choice["x"],
                "y": choice["y"],
                "z": z_value,
                "yaw": choice["yaw"],
                "note": choice["note"],
            }],
        }
        print(f"{map_name:14s} {choice['target']:24s} z={z_value} nearest={nearest_dist} {nearest_model}")

    plan = {
        "batch": 37,
        "date": "2026-11-23",
        "theme": "高楼旅客沙发、站台候车边桌、营地折叠操作台、农场户外圆桌",
        "notes": "只改 ENTITIES lump，不重编译；四件均为 prop_dynamic_override / solid=0 / 纯视觉。海岛 c1 需重打 island_campaign.vpk；农场 VMF 在 harness 根目录。",
        "maps": maps,
    }
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
