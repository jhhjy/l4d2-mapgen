# -*- coding: utf-8 -*-
"""第三十五批：读候选表写最终安装计划；不改 VMF/BSP。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAND = ROOT / "reports" / "all_maps_detail_round35_candidates_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_plan_round35_20261123.json"

CHOICES = {
    "skyscraper_c2": {
        "target": "c2_detail_plazatable",
        "x": 1400.0,
        "y": 1930.0,
        "yaw": 0,
        "camera": {"pos": "1200 2000 420", "pitch": 18, "yaw": 350},
        "camera2": {"pos": "1250 1980 410", "pitch": 24, "yaw": 350},
        "note": "废弃出租车旁木椅西侧约110，补一张小圆桌，做街边临时休息点；机位从西侧向东拍，木椅、出租车、圆桌同框。",
    },
    "skyscraper_c3": {
        "target": "c3_detail_fountainpot",
        "x": 1510.0,
        "y": 1950.0,
        "yaw": 0,
        "camera": {"pos": "1150 2080 435", "pitch": 15, "yaw": 340},
        "camera2": {"pos": "1250 2050 420", "pitch": 18, "yaw": 338},
        "note": "干涸喷泉东北侧约141，补一盆高绿植，给广场加一点绿化；机位从西南向东拍，喷泉与绿植同框。",
    },
    "metro_c1": {
        "target": "m1_detail_whitechair",
        "cand_target": "m1_detail_suitcase",
        "model": "models/props_urban/plastic_chair001.mdl",
        "x": -1520.0,
        "y": -1140.0,
        "z": -664.262,
        "yaw": 20,
        "camera": {"pos": "-1240 -1040 -650", "pitch": 18, "yaw": 200},
        "camera2": {"pos": "-1360 -1130 -650", "pitch": 22, "yaw": 190},
        "note": "站台候车区西侧、红扶手椅西南约81，补一把白色塑料候车椅，和蓝长椅、红扶手椅形成临时候车角；机位从东向西拍，白椅居中、红椅和行李推车作背景。",
    },
    "island_c2": {
        "target": "i2_detail_supplycrate",
        "x": -1850.0,
        "y": -1590.0,
        "yaw": 0,
        "camera": {"pos": "-1800 -1350 1280", "pitch": 18, "yaw": 270},
        "camera2": {"pos": "-1800 -1470 1260", "pitch": 28, "yaw": 270},
        "note": "营地北侧空草地约130，补一只木补给箱，和睡袋、营火、野餐桌形成营地物资角；机位从北向南拍。",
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
        "batch": 35,
        "date": "2026-11-23",
        "theme": "街边小圆桌、喷泉旁绿植、站台候车白椅、营地补给木箱",
        "notes": "只改 ENTITIES lump，不重编译；四件均为 prop_dynamic_override / solid=0 / 纯视觉。海岛 c2 需重打 island_campaign.vpk。",
        "maps": maps,
    }
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
