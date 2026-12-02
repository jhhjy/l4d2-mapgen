# -*- coding: utf-8 -*-
"""把第三十四批合并进总表 JSON，并记录 m3 三次落点迭代与安装记录重建过程。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TOTAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round34_verify_20261123.json"
INSTALL = ROOT / "reports" / "all_maps_detail_round34_install_20261123.json"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round34_20261123.json"

# 合并前先留一份 round33 口径，便于回滚校对。
backup = TOTAL.with_suffix(".json.before-round34")
if not backup.exists():
    shutil.copy2(TOTAL, backup)

total = json.loads(TOTAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))
install = {x["map"]: x for x in json.loads(INSTALL.read_text(encoding="utf-8"))}
plan = json.loads(PLAN.read_text(encoding="utf-8"))

total_bsp = verify["total_bsp_bytes"]
baseline = 218439496
round34_start = 226930822
total["generated_at"] = "2026-11-23T22:20:00+08:00"
total["rounds"] = 34
total["total_added_props"] = 170
total["total_bsp_size_final"] = total_bsp
total["total_bsp_delta"] = total_bsp - baseline
total["total_bsp_delta_percent"] = round((total_bsp - baseline) / baseline * 100, 4)
total["total_pvs_bytes"] = verify["total_pvs_bytes"]
total["all_pvs_same"] = True
total["all_smoke_pass"] = True
total["all_game_copies_same"] = True
total["map_totals"] = verify["map_totals"]
smoke = "reports/walk_run/smoke_round34_final_20261123.log"
if smoke not in total["smoke_logs"]:
    total["smoke_logs"] = total["smoke_logs"] + [smoke]

# 168 个 detail + 第一轮两台旧车 = 170。
total["count_audit"] = {
    "detail_targets_in_vmf": 168,
    "non_detail_added_entities": 2,
    "non_detail_targets": ["c2_abandoned_taxi", "c3_abandoned_hatch"],
    "total_added_props": 170,
    "per_map_detail_counts": {
        "skyscraper_c1": 16, "skyscraper_c2": 15, "skyscraper_c3": 15,
        "metro_c1": 15, "metro_c2": 15, "metro_c3": 15,
        "maze_alone": 15, "island_c1": 16, "island_c2": 15,
        "island_c3": 15, "wheat_c1": 16,
    },
    "note": "168 个 detail targetname + c2 出租车、c3 掀背车 = 170；c1/i1/wheat 各 16，其余 15，m3 已补到 15。",
}

entities = []
for map_name in ("metro_c3", "skyscraper_c1", "island_c1", "wheat_c1"):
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
for map_name in ("metro_c3", "skyscraper_c1", "island_c1", "wheat_c1"):
    d = install[map_name]
    deltas.append({
        "map": map_name,
        "before": d["bsp_before"],
        "after": d["bsp_after"],
        "delta": d["bsp_after"] - d["bsp_before"],
        "ent_before": d["ent_before"],
        "ent_after": d["ent_after"],
    })

total["round34"] = {
    "scope": "站台保洁角失物、广场绿植、营地烧烤气罐、农场汽油桶",
    "new_entity_count": 4,
    "new_entities": entities,
    "bsp_deltas": deltas,
    "total_bsp_delta_round34": total_bsp - round34_start,
    "total_bsp_after_round34": total_bsp,
    "total_bsp_delta_percent": round((total_bsp - round34_start) / round34_start * 100, 4),
    "cumulative_delta_bytes": total_bsp - baseline,
    "cumulative_delta_percent": round((total_bsp - baseline) / baseline * 100, 4),
    "install_json": "reports/all_maps_detail_round34_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round34_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round34_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round34_20261123.json",
    "candidates_json": "reports/all_maps_detail_round34_candidates_20261123.json",
    "m3b_candidates_json": "reports/all_maps_detail_round34_m3b_candidates_20261123.json",
    "smoke_log": smoke,
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round34_m3_suitcase4_a.png",
        "reports/walk_run/round34_m3_suitcase4_b.png",
        "reports/walk_run/round34_c1_planter3_a.png",
        "reports/walk_run/round34_c1_planter3_b.png",
        "reports/walk_run/round34_i1_propane2_a.png",
        "reports/walk_run/round34_i1_propane3_a.png",
        "reports/walk_run/round34_wheat_gascan_a.png",
        "reports/walk_run/round34_wheat_gascan_b.png",
        "reports/walk_run/round34_contact_sheet.png",
    ],
    "discarded": [
        "reports/walk_run/round34_m3_suitcase_a.png",
        "reports/walk_run/round34_m3_suitcase_b.png",
        "reports/walk_run/round34_m3_suitcase2_a.png",
        "reports/walk_run/round34_m3_suitcase2_b.png",
        "reports/walk_run/round34_m3_suitcase3_a.png",
        "reports/walk_run/round34_m3_suitcase3_b.png",
        "reports/walk_run/round34_m3_clean_corner_a.png",
        "reports/walk_run/round34_m3_clean_corner_b.png",
        "reports/walk_run/round34_c1_planter_a.png",
        "reports/walk_run/round34_c1_planter_b.png",
        "reports/walk_run/round34_c1_planter2_a.png",
        "reports/walk_run/round34_c1_planter2_b.png",
        "reports/walk_run/round34_i1_propane_a.png",
        "reports/walk_run/round34_i1_propane_b.png",
        "reports/walk_run/round34_i1_propane2_b.png",
    ],
    "vpk": {
        "bytes": 52176381,
        "sha256": "B663F1DD540D4BF2A12F984158F1BACD8FB7DE65FE04EAF7BCB3FA4363765DBF",
        "previous_bytes": 52145406,
        "previous_sha256": "056AF118B0929E72CB47D3CCA4CC1806104BB61B629A418DAE5367FCA1E60F58",
        "note": "island_c1 改动后重打海岛包；工作区/addons/pack 三包同哈希，包内三张 BSP 与工作区一致。",
    },
    "install_record_rebuild": {
        "reason": "install_round34.py --maps metro_c3 覆盖了输出文件，c1/i1/wheat 三条记录丢失。",
        "method": "用安装前备份在临时目录复跑同一安装脚本，再与当前正式 VMF/BSP 逐字节比对。",
        "vmf_same_as_real": True,
        "bsp_same_as_real": True,
        "tool": "tool/rebuild_round34_install_record.py",
    },
    "status": "4/4 smoke PASS；18 flags 全 true；落点终检 all_ok=true",
}

TOTAL.write_text(json.dumps(total, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("TOTAL", total["rounds"], total["total_added_props"], total_bsp, total["total_bsp_delta_percent"])
