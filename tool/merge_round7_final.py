# -*- coding: utf-8 -*-
"""把第七批 22 实体并入最终汇总 JSON。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round7_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round7_verify_20261122.json"

final = json.loads(FINAL.read_text(encoding="utf-8"))
plan = json.loads(PLAN.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

# 1) 顶层总量：七轮 56 件，BSP 220,849,288。
final["generated_at"] = "2026-11-22T23:10:00+08:00"
final["rounds"] = 7
final["total_added_props"] = 56
final["total_bsp_size_final"] = 220849288
final["total_bsp_delta"] = 2409792
final["total_bsp_delta_percent"] = 1.1032
final["total_pvs_bytes"] = 32439014
final["all_pvs_same"] = True
final["all_smoke_pass"] = True
final["all_game_copies_same"] = True
final["smoke_logs"].append("reports/walk_run/smoke_round7_20261122.log")

# 2) 逐图 BSP/PVS 用第七批终态校验值。
final["map_totals"] = [
    {"map": name, "bsp_bytes": row["size"], "pvs_bytes": row["pvs_bytes"]}
    for name, row in verify["maps"].items()
]

# 3) 第七批实体明细，直接取安装计划，classname 已统一 override。
ents = []
for map_name, cfg in plan["maps"].items():
    for item in cfg["add"]:
        ents.append({
            "map": map_name,
            "target": item["target"],
            "model": item["model"],
            "origin": f"{item['x']} {item['y']} {item['z']}",
            "classname": item.get("classname", "prop_dynamic_override"),
            "yaw": item.get("yaw", 0),
            "note": item.get("note", ""),
        })

final["round7"] = {
    "scope": "每图 2 件成组生活/施工道具；不改几何/PVS/nav/碰撞",
    "new_entities": ents,
    "new_entity_count": len(ents),
    "install_json": "reports/all_maps_detail_round7_install_20261122.json",
    "verify_json": "reports/all_maps_detail_round7_verify_20261122.json",
    "points_json": "reports/all_maps_detail_round7_points_20261122.json",
    "smoke_log": "reports/walk_run/smoke_round7_20261122.log",
    "smoke_passed": verify["smoke"]["passed"],
    "smoke_failed": verify["smoke"]["failed"],
    "island_vpk": {
        "size": verify["vpk"]["size"],
        "sha256": verify["vpk"]["sha256"],
        "addon_same": verify["vpk"]["same"],
        "pack_same": verify["vpk"]["pack_same"],
        "inner": verify["vpk"]["inner"],
    },
    "screenshots": [
        "reports/walk_run/round7_c1_a.png",
        "reports/walk_run/round7_c2_a.png",
        "reports/walk_run/round7_c3_a.png",
        "reports/walk_run/round7_m1_a.png",
        "reports/walk_run/round7_m2_a.png",
        "reports/walk_run/round7_m3_a.png",
        "reports/walk_run/round7_maze_a.png",
        "reports/walk_run/round7_i1_a.png",
        "reports/walk_run/round7_i2_a.png",
        "reports/walk_run/round7_i3_a.png",
        "reports/walk_run/round7_wheat_a.png",
    ],
    "contact": "reports/walk_run/round7_details_contact_20261122.jpg",
    "note": "booth01 实拍为红色餐厅卡座，不是报刊亭；targetname 仍为 c1_detail_newsstand。",
}

final["historical"]["round7"] = "11 图各补 2 件成组生活/施工道具，共 22 件"
final["historical"]["round7_json"] = "reports/all_maps_detail_round7_install_20261122.json"
final["regression"]["fps_note"] = (
    "FPS 回归只覆盖前四批 20 个实体；第五/第六/第七批共 36 个小件未重跑 FPS，"
    "第七批 22 件也没有单独采样。"
)

FINAL.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[WRITE] {FINAL}")
print("rounds", final["rounds"], "props", final["total_added_props"],
      "bsp", final["total_bsp_size_final"], "round7", len(ents))
