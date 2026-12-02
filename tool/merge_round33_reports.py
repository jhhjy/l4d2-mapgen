# -*- coding: utf-8 -*-
"""把第三十三批合并进总表 JSON，并记录 m3 矮桌废弃、第四件替换为 i3 工具桶的过程。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TOTAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round33_verify_20261123.json"
INSTALL = ROOT / "reports" / "all_maps_detail_round33_install_20261123.json"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round33_20261123.json"

# 合并前先留一份 round32 口径，便于回滚校对。
backup = TOTAL.with_suffix(".json.before-round33")
if not backup.exists():
    shutil.copy2(TOTAL, backup)

total = json.loads(TOTAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))
install = {x["map"]: x for x in json.loads(INSTALL.read_text(encoding="utf-8"))}
plan = json.loads(PLAN.read_text(encoding="utf-8"))

total_bsp = verify["total_bsp_bytes"]
baseline = 218439496
total["generated_at"] = "2026-11-23T21:35:00+08:00"
total["rounds"] = 33
total["total_added_props"] = 166
total["total_bsp_size_final"] = total_bsp
total["total_bsp_delta"] = total_bsp - baseline
total["total_bsp_delta_percent"] = round((total_bsp - baseline) / baseline * 100, 4)
total["total_pvs_bytes"] = verify["total_pvs_bytes"]
total["all_pvs_same"] = True
total["all_smoke_pass"] = True
total["all_game_copies_same"] = True
total["map_totals"] = verify["map_totals"]
smoke = "reports/walk_run/smoke_round33_final_20261123.log"
if smoke not in total["smoke_logs"]:
    total["smoke_logs"] = total["smoke_logs"] + [smoke]

# 164 个 detail + 第一轮两台旧车 = 166。
total["count_audit"] = {
    "detail_targets_in_vmf": 164,
    "non_detail_added_entities": 2,
    "non_detail_targets": ["c2_abandoned_taxi", "c3_abandoned_hatch"],
    "total_added_props": 166,
    "per_map_detail_counts": {
        "skyscraper_c1": 15, "skyscraper_c2": 15, "skyscraper_c3": 15,
        "metro_c1": 15, "metro_c2": 15, "metro_c3": 14,
        "maze_alone": 15, "island_c1": 15, "island_c2": 15,
        "island_c3": 15, "wheat_c1": 15,
    },
    "note": "164 个 detail targetname + c2 出租车、c3 掀背车 = 166；m3 矮桌因巨柱遮挡废弃，m3 仍为 14。",
}

entities = []
for map_name in ("metro_c2", "maze_alone", "island_c2", "island_c3"):
    item = plan["maps"][map_name]["add"][0]
    entities.append({
        "map": map_name,
        "target": item["target"],
        "model": item["model"],
        "origin": f"{item['x']} {item['y']} {item['z']}",
        "yaw": item["yaw"],
        "classname": item["classname"],
        "note": item["note"],
    })

deltas = []
for map_name in ("metro_c2", "maze_alone", "island_c2", "island_c3"):
    d = install[map_name]
    deltas.append({
        "map": map_name,
        "before": d["bsp_before"],
        "after": d["bsp_after"],
        "delta": d["bsp_after"] - d["bsp_before"],
        "ent_before": d["ent_before"],
        "ent_after": d["ent_after"],
    })

total["round33"] = {
    "scope": "城市休闲与海岛营地：metro_c2 候车沙发椅、maze_alone 广场火烈鸟、island_c2 洗漱盆、island_c3 烧烤工具桶；m3 矮桌废弃",
    "new_entity_count": 4,
    "new_entities": entities,
    "bsp_deltas": deltas,
    "total_bsp_delta_round33": total_bsp - 226715878,
    "total_bsp_after_round33": total_bsp,
    "total_bsp_delta_percent": round((total_bsp - 226715878) / 226715878 * 100, 4),
    "cumulative_delta_bytes": total_bsp - baseline,
    "cumulative_delta_percent": round((total_bsp - baseline) / baseline * 100, 4),
    "install_json": "reports/all_maps_detail_round33_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round33_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round33_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round33_20261123.json",
    "candidates_json": "reports/all_maps_detail_round33_candidates_20261123.json",
    "i3_candidates_json": "reports/all_maps_detail_round33_i3_candidates_20261123.json",
    "smoke_log": smoke,
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round33_m2_sofa5_a.png",
        "reports/walk_run/round33_m2_sofa5_detail_a.png",
        "reports/walk_run/round33_maze_flamingo_a.png",
        "reports/walk_run/round33_maze_flamingo_b.png",
        "reports/walk_run/round33_i2_washbasin2_a.png",
        "reports/walk_run/round33_i2_washbasin2_detail_a.png",
        "reports/walk_run/round33_i3_toolbucket6_a.png",
        "reports/walk_run/round33_i3_toolbucket6c_a.png",
        "reports/walk_run/round33_contact_sheet.png",
    ],
    "discarded": [
        "reports/walk_run/round33_m2_sofa_a.png",
        "reports/walk_run/round33_m2_sofa_b.png",
        "reports/walk_run/round33_m2_sofa2_a.png",
        "reports/walk_run/round33_m2_sofa2_b.png",
        "reports/walk_run/round33_m2_sofa3_a.png",
        "reports/walk_run/round33_m2_sofa3_b.png",
        "reports/walk_run/round33_m2_sofa4_a.png",
        "reports/walk_run/round33_m2_sofa4_b.png",
        "reports/walk_run/round33_m2_sofa5_b.png",
        "reports/walk_run/round33_m3_lowtable_a.png",
        "reports/walk_run/round33_m3_lowtable_b.png",
        "reports/walk_run/round33_m3_lowtable2_a.png",
        "reports/walk_run/round33_m3_lowtable2_b.png",
        "reports/walk_run/round33_i2_washbasin_a.png",
        "reports/walk_run/round33_i2_washbasin_b.png",
        "reports/walk_run/round33_i2_washbasin2_b.png",
        "reports/walk_run/round33_i3_toolbucket_a.png",
        "reports/walk_run/round33_i3_toolbucket_b.png",
        "reports/walk_run/round33_i3_toolbucket2_a.png",
        "reports/walk_run/round33_i3_toolbucket2_b.png",
        "reports/walk_run/round33_i3_toolbucket3_a.png",
        "reports/walk_run/round33_i3_toolbucket3_b.png",
        "reports/walk_run/round33_i3_toolbucket4_a.png",
        "reports/walk_run/round33_i3_toolbucket4_b.png",
        "reports/walk_run/round33_i3_toolbucket5_a.png",
        "reports/walk_run/round33_i3_toolbucket5_b.png",
        "reports/walk_run/round33_i3_toolbucket6_b.png",
        "reports/walk_run/round33_i3_toolbucket6b_a.png",
    ],
    "vpk": {
        "bytes": 52145406,
        "sha256": "056AF118B0929E72CB47D3CCA4CC1806104BB61B629A418DAE5367FCA1E60F58",
        "note": "island_c2/i3 改动后重打海岛包；工作区/addons/pack 三包同哈希，包内三张 BSP 与工作区一致",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；四图 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。m3 矮桌因站台巨柱夹缝多次机位均无可用构图，回滚后本批第四件改为 island_c3 工具桶；i3 先后试过烧烤炉北侧、烤炉东侧、警车旁，均被车/空地破坏，最终落到冰桶旁 1860 1610，环境图能同时框住冰桶、野餐桌、椅子和营火区。",
    "status": "4/4 smoke PASS；16 flags 全 true",
}

TOTAL.write_text(json.dumps(total, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("TOTAL", total["rounds"], total["total_added_props"], total_bsp, total["total_bsp_delta_percent"])
