# -*- coding: utf-8 -*-
"""把第三十五批合并进 11 图总表 JSON，并记录 m1 三次改件与贴地修正过程。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TOTAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round35_verify_20261123.json"
INSTALL = ROOT / "reports" / "all_maps_detail_round35_install_20261123.json"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round35_20261123.json"

# 合并前留一份第三十四批口径，便于回滚校对。
backup = TOTAL.with_suffix(".json.before-round35")
if not backup.exists():
    shutil.copy2(TOTAL, backup)

total = json.loads(TOTAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))
install = {x["map"]: x for x in json.loads(INSTALL.read_text(encoding="utf-8"))}
plan = json.loads(PLAN.read_text(encoding="utf-8"))

total_bsp = verify["total_bsp_bytes"]
baseline = 218439496
round35_start = 227139009
total["generated_at"] = "2026-11-23T22:45:00+08:00"
total["rounds"] = 35
total["total_added_props"] = 174
total["total_bsp_size_final"] = total_bsp
total["total_bsp_delta"] = total_bsp - baseline
total["total_bsp_delta_percent"] = round((total_bsp - baseline) / baseline * 100, 4)
total["total_pvs_bytes"] = verify["total_pvs_bytes"]
total["all_pvs_same"] = True
total["all_smoke_pass"] = True
total["all_game_copies_same"] = True
total["map_totals"] = verify["map_totals"]
smoke = "reports/walk_run/smoke_round35_final_20261123.log"
if smoke not in total["smoke_logs"]:
    total["smoke_logs"] = total["smoke_logs"] + [smoke]

# 172 个 detail + 第一轮两台旧车 = 174。
total["count_audit"] = {
    "detail_targets_in_vmf": 172,
    "non_detail_added_entities": 2,
    "non_detail_targets": ["c2_abandoned_taxi", "c3_abandoned_hatch"],
    "total_added_props": 174,
    "per_map_detail_counts": {
        "skyscraper_c1": 16, "skyscraper_c2": 16, "skyscraper_c3": 16,
        "metro_c1": 16, "metro_c2": 15, "metro_c3": 15,
        "maze_alone": 15, "island_c1": 16, "island_c2": 16,
        "island_c3": 15, "wheat_c1": 16,
    },
    "note": "172 个 detail targetname + c2 出租车、c3 掀背车 = 174；c1/c2/c3/m1/i1/i2/wheat 各 16，其余 15。",
}

entities = []
for map_name in ("skyscraper_c2", "skyscraper_c3", "metro_c1", "island_c2"):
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
for map_name in ("skyscraper_c2", "skyscraper_c3", "metro_c1", "island_c2"):
    d = install[map_name]
    deltas.append({
        "map": map_name,
        "before": d["bsp_before"],
        "after": d["bsp_after"],
        "delta": d["bsp_after"] - d["bsp_before"],
        "ent_before": d["ent_before"],
        "ent_after": d["ent_after"],
    })

total["round35"] = {
    "scope": "广场街边小圆桌、喷泉旁绿植、站台候车白椅、营地补给木箱",
    "new_entity_count": 4,
    "new_entities": entities,
    "bsp_deltas": deltas,
    "total_bsp_delta_round35": total_bsp - round35_start,
    "total_bsp_after_round35": total_bsp,
    "total_bsp_delta_percent": round((total_bsp - round35_start) / round35_start * 100, 4),
    "cumulative_delta_bytes": total_bsp - baseline,
    "cumulative_delta_percent": round((total_bsp - baseline) / baseline * 100, 4),
    "install_json": "reports/all_maps_detail_round35_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round35_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round35_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round35_20261123.json",
    "candidates_json": "reports/all_maps_detail_round35_candidates_20261123.json",
    "smoke_log": smoke,
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round35_c2_table_a.png",
        "reports/walk_run/round35_c2_table_b.png",
        "reports/walk_run/round35_c3_pot_a.png",
        "reports/walk_run/round35_c3_pot_b.png",
        "reports/walk_run/round35_m1_whitechair_final_a.png",
        "reports/walk_run/round35_m1_whitechair_final_b.png",
        "reports/walk_run/round35_i2_crate_a.png",
        "reports/walk_run/round35_i2_crate_b.png",
        "reports/walk_run/round35_contact_sheet.png",
    ],
    "discarded": [
        "reports/walk_run/round35_m1_suitcase_a.png",
        "reports/walk_run/round35_m1_suitcase_b.png",
        "reports/walk_run/round35_m1_whitechair_a.png",
        "reports/walk_run/round35_m1_whitechair_b.png",
        "reports/walk_run/round35_m1_whitechair2_a.png",
        "reports/walk_run/round35_m1_whitechair2_b.png",
        "reports/walk_run/round35_m1_whitechair3_a.png",
        "reports/walk_run/round35_m1_whitechair3_b.png",
    ],
    "m1_iterations": {
        "suitcase": "首版 -1370 -1140 -665.5 yaw20，行李箱在暗色湿地面里偏小偏暗，环境图被前景木箱压住，弃用。",
        "whitechair_same_spot": "-1370 -1140 白椅被蓝长椅和排队柱夹住，细节图被长椅完全挡住，弃用。",
        "whitechair_west": "移到 -1520 -1140，位于红扶手椅西南约 80.6；白椅与红椅、蓝长椅同框。",
        "model_fix": "首版 make_plan_round35.py 仍沿用候选表 luggage1 模型，只换了 targetname；修正为先写 choice.model，再重装为 plastic_chair001。",
        "ground_fix": "plastic_chair001 hull min z -1.737686，初版 z -665.5 会让底部穿地约 1.24；按 floor -666 反算 z -664.262，落点终检 floor=true。",
    },
    "vpk": {
        "bytes": 52204542,
        "sha256": "CB5A06337A653A79FF28F5117130468FC4A986BC8F9D839A5B0240B39DB3A34E",
        "previous_bytes": 52176381,
        "previous_sha256": "B663F1DD540D4BF2A12F984158F1BACD8FB7DE65FE04EAF7BCB3FA4363765DBF",
        "note": "island_c2 改动后重打海岛包；工作区/addons/pack 三包同哈希，包内三张 BSP 与工作区一致。",
    },
    "status": "4/4 smoke PASS；18 flags 全 true；落点终检 all_ok=true",
}

TOTAL.write_text(json.dumps(total, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("TOTAL", total["rounds"], total["total_added_props"], total_bsp, total["total_bsp_delta_percent"])
