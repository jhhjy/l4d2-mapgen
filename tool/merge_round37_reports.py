# -*- coding: utf-8 -*-
"""把第三十七批终态合并进 11 图总表，并同步顶层统计字段。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
P = ROOT / "reports" / "all_maps_details_final_20261122.json"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round37_20261123.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round37_verify_20261123.json"

data = json.loads(P.read_text(encoding="utf-8"))
plan = json.loads(PLAN.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

new_sizes = {
    "skyscraper_c1": 29476286,
    "metro_c1": 17078217,
    "island_c1": 7574435,
    "wheat_c1": 15344471,
}
for row in data["map_totals"]:
    if row["map"] in new_sizes:
        row["bsp_bytes"] = new_sizes[row["map"]]

data["generated_at"] = "2026-11-23T23:55:00+08:00"
data["rounds"] = 37
data["total_added_props"] = 182
data["total_bsp_size_final"] = 227838617
data["total_bsp_delta"] = 9399121
data["total_bsp_delta_percent"] = 4.3028
data["total_pvs_bytes"] = 32439014
data["all_pvs_same"] = True
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True
data["smoke_logs"].append("reports/walk_run/smoke_round37_final2_20261123.log")

entities = []
for map_name, cfg in plan["maps"].items():
    item = cfg["add"][0]
    entities.append({
        "map": map_name,
        "target": item["target"],
        "model": item["model"],
        "origin": f"{item['x']} {item['y']} {item['z']}",
        "yaw": item["yaw"],
        "classname": item["classname"],
        "note": item["note"],
    })

deltas = [
    {"map": "skyscraper_c1", "before": 29416166, "after": 29476286, "delta": 60120, "ent_before": 59798, "ent_after": 60110},
    {"map": "metro_c1", "before": 16995377, "after": 17078217, "delta": 82840, "ent_before": 82497, "ent_after": 82825},
    {"map": "island_c1", "before": 7543152, "after": 7574435, "delta": 31283, "ent_before": 30960, "ent_after": 31283},
    {"map": "wheat_c1", "before": 15306571, "after": 15344471, "delta": 37900, "ent_before": 37579, "ent_after": 37895},
]

data["round37"] = {
    "scope": "旅客休息沙发、站台候车边桌、营地折叠桌、农场野餐桌",
    "new_entity_count": 4,
    "new_entities": entities,
    "bsp_deltas": deltas,
    "total_bsp_delta_round37": 212143,
    "total_bsp_after_round37": 227838617,
    "total_bsp_delta_percent": 0.0932,
    "cumulative_delta_bytes": 9399121,
    "cumulative_delta_percent": 4.3028,
    "install_json": "reports/all_maps_detail_round37_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round37_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round37_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round37_20261123.json",
    "candidates_json": "reports/all_maps_detail_round37_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round37_final2_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round37_c1_sofa_a.png",
        "reports/walk_run/round37_c1_sofa_b.png",
        "reports/walk_run/round37_m1_sidetable_a.png",
        "reports/walk_run/round37_m1_sidetable_b.png",
        "reports/walk_run/round37_i1_foldingtable_a.png",
        "reports/walk_run/round37_i1_foldingtable_b.png",
        "reports/walk_run/round37_wheat_patio3_a.png",
        "reports/walk_run/round37_wheat_patio3_b.png",
    ],
    "discarded": [
        {
            "model": "models/props_urban/round_table_umbrella002.mdl",
            "reason": "实拍只显示平躺伞面、没有桌腿，像伞盖掉在地上",
        },
        {
            "model": "models/props_interiors/table_cafeteria.mdl",
            "reason": "模型自带明显黑色方形假阴影，画面脏",
        },
    ],
    "wheat_model_iterations": {
        "final": "models/props_interiors/table_picnic.mdl",
        "attempts": 3,
        "recovery": "每次试装前从 maps/_all_details_round37_backup_20261123 恢复 wheat VMF/BSP，未叠加重复 targetname",
    },
    "vpk": {
        "before_bytes": 52234029,
        "after_bytes": 52265312,
        "sha256": "87D13E78A6381E6D34D46CEE91A923A2D4185994369411AB66F33C99EA62E3D2",
        "copies_same": True,
        "inner_bsp_same_as_workspace": True,
    },
    "verify_flags_all_true": all(verify["flags"].values()),
    "status": "4/4 smoke PASS；18 flags 全 true；落点终检 all_ok=true",
}

P.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(P.stat().st_size, data["rounds"], data["total_added_props"], data["total_bsp_size_final"])
print("round37 flags", data["round37"]["verify_flags_all_true"])
