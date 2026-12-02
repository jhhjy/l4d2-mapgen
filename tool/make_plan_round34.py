# -*- coding: utf-8 -*-
"""第三十四批：读候选表写最终安装计划；不改 VMF/BSP。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAND = ROOT / "reports" / "all_maps_detail_round34_candidates_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_plan_round34_20261123.json"

CAND_M3B = ROOT / "reports" / "all_maps_detail_round34_m3b_candidates_20261123.json"

CHOICES = {
    "metro_c3": {
        "cand_file": "m3b",
        "target": "m3_detail_suitcase",
        "x": -3030.0,
        "y": 380.0,
        "z": -671.5,
        "yaw": 30,
        "camera": {"pos": "-3000 220 -610", "pitch": 15, "yaw": 100},
        "camera2": {"pos": "-3010 300 -630", "pitch": 22, "yaw": 100},
        "note": "保洁角垃圾桶前方约80，补一只大号行李箱，做站台保洁员捡到的失物；机位从南侧看向保洁角，拖把桶、垃圾桶、油桶同框。",
    },
    "skyscraper_c1": {
        "target": "c1_detail_planter",
        "x": -1890.0,
        "y": -2130.0,
        "yaw": 0,
        "camera": {"pos": "-1700 -2130 650", "pitch": 18, "yaw": 180},
        "camera2": {"pos": "-1750 -2130 620", "pitch": 18, "yaw": 180},
        "note": "广场 ATM/出租车旁约110，补一盆高绿植，做街角店面绿化；机位从东侧向西拍，绿植居中，ATM、电话亭、餐车与出租车同框。",
    },
    "island_c1": {
        "target": "i1_detail_propane",
        "x": 1480.0,
        "y": 330.0,
        "yaw": 0,
        "camera": {"pos": "1500 560 790", "pitch": 18, "yaw": 265},
        "camera2": {"pos": "1500 450 700", "pitch": 25, "yaw": 265},
        "note": "营地烧烤炉与轮胎之间约104，补一只丙烷气罐，做露营炊事备料；机位从北向南低机位拍，烧烤炉、野餐桌、轮胎同框。",
    },
    "wheat_c1": {
        "target": "wheat_detail_gascan",
        "x": 1840.0,
        "y": 2660.0,
        "yaw": 20,
        "camera": {"pos": "1900 2850 600", "pitch": 16, "yaw": 255},
        "camera2": {"pos": "1880 2760 570", "pitch": 26, "yaw": 255},
        "note": "农场油泵与拖拉机之间约92，补一只红色汽油桶，做农机补给点；机位从南侧草地向北拍，油泵、拖拉机、干草垛同框。",
    },
}


def main() -> int:
    cand = json.loads(CAND.read_text(encoding="utf-8"))
    cand_m3b = json.loads(CAND_M3B.read_text(encoding="utf-8"))
    maps = {}
    for map_name, choice in CHOICES.items():
        key = f"{map_name}:{choice['target']}"
        block = cand_m3b if choice.get("cand_file") == "m3b" else cand[key]
        match = None
        for item in block["top"]:
            if abs(item["x"] - choice["x"]) < 0.1 and abs(item["y"] - choice["y"]) < 0.1:
                match = item
                break
        # 手调落点允许直接给 z（探针已核对 floor/LOS，当前图内已存在同名实体时用）
        z_value = choice.get("z", match["z"] if match else None)
        if z_value is None:
            raise RuntimeError(f"{key} 终选坐标不在候选表内，先复核探针")
        nearest_dist = match["nearest_dist"] if match else None
        nearest_model = match["nearest_model"] if match else None
        vmf = ROOT / "maps" / "campaign" / f"{map_name}.vmf"
        if map_name == "wheat_c1":
            # wheat 的 VMF 源文件在父目录 harness 下，BSP 才在工作区。
            vmf = Path(r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf")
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
        print(f"{map_name:14s} {choice['target']:24s} z={z_value} nearest={nearest_dist} {nearest_model}")

    plan = {
        "batch": 34,
        "date": "2026-11-23",
        "theme": "站台失物角、广场绿植、营地烧烤气罐、农场汽油桶",
        "notes": "只改 ENTITIES lump，不重编译；四件均为 prop_dynamic_override / solid=0 / 纯视觉。海岛 c1 需重打 island_campaign.vpk。",
        "maps": maps,
    }
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
