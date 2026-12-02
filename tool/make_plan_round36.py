# -*- coding: utf-8 -*-
"""第三十六批：读候选表写最终安装计划；不改 VMF/BSP。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAND = ROOT / "reports" / "all_maps_detail_round36_candidates_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_plan_round36_20261123.json"

CHOICES = {
    "metro_c2": {
        "target": "m2_detail_coffeetable",
        "x": -2100.0,
        "y": 350.0,
        "yaw": 90,
        "camera": {"pos": "-2100 520 -610", "pitch": 18, "yaw": 270},
        "camera2": {"pos": "-2100 450 -640", "pitch": 22, "yaw": 270},
        "note": "候车沙发西端约100，补一张长方形矮茶几，和蓝色沙发椅、商业亭、长椅组成完整候车角；机位从南向北拍，茶几与沙发同框。",
    },
    "metro_c3": {
        "target": "m3_detail_mailbox",
        "x": -2980.0,
        "y": 270.0,
        "yaw": 270,
        "camera": {"pos": "-2880 450 -630", "pitch": 18, "yaw": 250},
        "camera2": {"pos": "-2920 380 -650", "pitch": 22, "yaw": 241},
        "note": "站台长椅西端约89，补一只蓝色邮筒，做站台出口旁的投信点；机位从东南向西北拍，邮筒、长椅、泡沫杯同框。",
    },
    "maze_alone": {
        "target": "maze_detail_newspaper",
        "x": 1880.0,
        "y": 710.0,
        "yaw": 270,
        "camera": {"pos": "1900 1000 60", "pitch": 18, "yaw": 270},
        "camera2": {"pos": "1900 860 45", "pitch": 25, "yaw": 265},
        "note": "街角消防栓西北约110，补一组四联报刊箱，做废弃街区的街边售报点；机位从北向南拍，报刊箱与消防栓、电气箱同框。",
    },
    "island_c3": {
        "target": "i3_detail_supplycrate",
        "x": 1920.0,
        "y": 1450.0,
        "z": 856.09,
        "yaw": 15,
        "camera": {"pos": "1900 1270 900", "pitch": 18, "yaw": 92},
        "camera2": {"pos": "1920 1320 890", "pitch": 22, "yaw": 90},
        "note": "营地野餐桌北侧约92、避开街灯杆，补一只木补给箱，和野餐桌、白椅、烧烤桶形成完整营地物资角；机位从南向北拍。",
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
        stem = ROOT / "maps" / "maze_alone" if map_name == "maze_alone" else ROOT / "maps" / "campaign" / map_name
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
        "batch": 36,
        "date": "2026-11-23",
        "theme": "候车沙发茶几、站台蓝色邮筒、街角报刊箱、营地补给木箱",
        "notes": "只改 ENTITIES lump，不重编译；四件均为 prop_dynamic_override / solid=0 / 纯视觉。海岛 c3 需重打 island_campaign.vpk。",
        "maps": maps,
    }
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
