# -*- coding: utf-8 -*-
"""把第十八批结果并入总 JSON，保持顶层汇总、map_totals、rounds 一致。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round18_verify_20261123.json"

data = json.loads(FINAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

data["generated_at"] = "2026-11-23T06:35:00+08:00"
data["rounds"] = 18
data["total_added_props"] = 106
data["total_bsp_size_final"] = 222989875
data["total_bsp_delta"] = 4550379
data["total_bsp_delta_percent"] = 2.0831
data["total_pvs_bytes"] = 32439014
data["all_pvs_same"] = True
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True

# map_totals 用第十八批终态覆盖
data["map_totals"] = verify["map_totals"]

smoke = "reports/walk_run/smoke_round18_20261123.log"
if smoke not in data["smoke_logs"]:
    data["smoke_logs"].append(smoke)

data.setdefault("historical", {})["round18"] = (
    "地铁站台售货机/报刊箱 + 迷宫垃圾桶 + 海岛三胎堆；m2 售货机 yaw 225、向西避墙；i2 直立单胎换 tirestack3"
)
data["historical"]["round18_json"] = "reports/all_maps_detail_round18_install_20261123.json"

if isinstance(data.get("regression"), dict):
    data["regression"]["fps_note"] = (
        "FPS 回归只覆盖前四批 20 个实体；第五/第六/第七批共 36 个小件、第八批 9 个、第九批 7 个、"
        "第十批 3 个、第十一批 3 个、第十二批 4 个、第十三批 4 个、第十四批 4 个、第十五批 4 个、"
        "第十六批 4 个、第十七批 4 个、第十八批 4 个都没有重跑 FPS。"
    )

data["round18"] = {
    "scope": "地铁站台自动售货机/报刊箱 + 迷宫轮式垃圾桶 + 海岛三只旧轮胎堆；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "metro_c2", "target": "m2_detail_vending",
            "model": "models/props_office/vending_machine01.mdl",
            "origin": "-3000 410 -670.5", "yaw": 225,
            "classname": "prop_dynamic_override",
            "note": "站台西侧、traffic_barrel 西南约 181.1；实拍正面 COLD DRINKS $1.25，向西避墙后四角全清",
        },
        {
            "map": "metro_c3", "target": "m3_detail_newspaper",
            "model": "models/props_street/newspaper_dispensers.mdl",
            "origin": "-2820 560 -669.7", "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "站台西侧、oil_drum001 东北约 148.7；四台报刊箱，正面报纸封面可读",
        },
        {
            "map": "maze_alone", "target": "maze_detail_trashbin",
            "model": "models/props_junk/trashbin01a.mdl",
            "origin": "1800 2440 22.4", "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场东南角、cardboard_box04 北侧约 150.0；黑色轮式垃圾桶",
        },
        {
            "map": "island_c2", "target": "i2_detail_tirestack",
            "model": "models/props/de_prodigy/tirestack3.mdl",
            "origin": "-2070 -2140 1226.9", "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "营地西南土路、wood_pallet001a 西南约 150.0；三胎带木托，替换直立单胎 tire001",
        },
    ],
    "bsp_deltas": [
        {"map": "metro_c2", "before": 23178799, "after": 23267888, "delta": 89089},
        {"map": "metro_c3", "before": 22162397, "after": 22239298, "delta": 76901},
        {"map": "maze_alone", "before": 22434550, "after": 22498029, "delta": 63479},
        {"map": "island_c2", "before": 7661049, "after": 7688249, "delta": 27200},
    ],
    "total_bsp_delta_round18": 256669,
    "total_bsp_after_round18": 222989875,
    "total_bsp_delta_percent": 0.1152,
    "install_json": "reports/all_maps_detail_round18_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round18_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round18_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round18_20261123.json",
    "candidates_json": "reports/all_maps_detail_round18_candidates_20261123.json",
    "smoke_log": smoke,
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round18_m2_vending_final_a.png",
        "reports/walk_run/round18_m2_vending_final_b.png",
        "reports/walk_run/round18_m3_newspaper3_a.png",
        "reports/walk_run/round18_maze_trashbin_a.png",
        "reports/walk_run/round18_i2_tirestack_a.png",
        "reports/walk_run/round18_details_contact_20261123.jpg",
    ],
    "discarded": [
        "reports/walk_run/round18_i2_tire_a.png",
        "reports/walk_run/round18_m2_vending2_a.png",
        "reports/walk_run/round18_m2_vending2_b.png",
        "reports/walk_run/round18_m2_probe_a.png",
        "reports/walk_run/round18_m2_probe_b.png",
        "reports/walk_run/round18_m2_probe2_a.png",
        "reports/walk_run/round18_m2_probe2_b.png",
        "reports/walk_run/round18_m3_probe_a.png",
        "reports/walk_run/round18_m3_probe_b.png",
        "reports/walk_run/round18_m3_newspaper2_a.png",
    ],
    "vpk": {
        "bytes": 51942533,
        "sha256": "E36B10BC5DE03565197C3498440070546AE5D1DB27FE39E2A99D61A809D7E3A3",
        "note": "海岛 i2 轮胎堆进 VPK；工作区/addons/pack 三包同哈希，包内 c2 7,688,249 / 3EF9F1C8…",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0；第十八批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。m2 售货机 x -2970→-3000 避右后角贴墙；i2 直立 tire001 换 tirestack3。",
    "status": "4/4 smoke PASS；14 flags 全 true",
}

FINAL.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("WRITE", FINAL)
print("rounds", data["rounds"], "props", data["total_added_props"], "bsp", data["total_bsp_size_final"])
