# -*- coding: utf-8 -*-
"""把第三十六批合并进 11 图总表 JSON，并记录 i3 避开路灯杆的二次安装。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TOTAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round36_verify_20261123.json"
INSTALL = ROOT / "reports" / "all_maps_detail_round36_install_20261123.json"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round36_20261123.json"

# 合并前留一份第三十五批口径，便于回滚校对。
backup = TOTAL.with_suffix(".json.before-round36")
if not backup.exists():
    shutil.copy2(TOTAL, backup)

total = json.loads(TOTAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))
install = {x["map"]: x for x in json.loads(INSTALL.read_text(encoding="utf-8"))}
plan = json.loads(PLAN.read_text(encoding="utf-8"))

total_bsp = verify["total_bsp_bytes"]
baseline = 218439496
round36_start = 227358250
total["generated_at"] = "2026-11-23T23:20:00+08:00"
total["rounds"] = 36
total["total_added_props"] = 178
total["total_bsp_size_final"] = total_bsp
total["total_bsp_delta"] = total_bsp - baseline
total["total_bsp_delta_percent"] = round((total_bsp - baseline) / baseline * 100, 4)
total["total_pvs_bytes"] = verify["total_pvs_bytes"]
total["all_pvs_same"] = True
total["all_smoke_pass"] = True
total["all_game_copies_same"] = True
total["map_totals"] = verify["map_totals"]
smoke = "reports/walk_run/smoke_round36_final_20261123.log"
if smoke not in total["smoke_logs"]:
    total["smoke_logs"] = total["smoke_logs"] + [smoke]

# 176 个 detail + 第一轮两台旧车 = 178。
total["count_audit"] = {
    "detail_targets_in_vmf": 176,
    "non_detail_added_entities": 2,
    "non_detail_targets": ["c2_abandoned_taxi", "c3_abandoned_hatch"],
    "total_added_props": 178,
    "per_map_detail_counts": {
        "skyscraper_c1": 16, "skyscraper_c2": 16, "skyscraper_c3": 16,
        "metro_c1": 16, "metro_c2": 16, "metro_c3": 16,
        "maze_alone": 16, "island_c1": 16, "island_c2": 16,
        "island_c3": 16, "wheat_c1": 16,
    },
    "note": "176 个 detail targetname + c2 出租车、c3 掀背车 = 178；11 张图现在全部 16 个 detail。",
}

entities = []
for map_name in ("metro_c2", "metro_c3", "maze_alone", "island_c3"):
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
for map_name in ("metro_c2", "metro_c3", "maze_alone", "island_c3"):
    d = install[map_name]
    deltas.append({
        "map": map_name,
        "before": d["bsp_before"],
        "after": d["bsp_after"],
        "delta": d["bsp_after"] - d["bsp_before"],
        "ent_before": d["ent_before"],
        "ent_after": d["ent_after"],
    })

total["round36"] = {
    "scope": "候车沙发茶几、站台蓝色邮筒、街角报刊箱、营地补给木箱",
    "new_entity_count": 4,
    "new_entities": entities,
    "bsp_deltas": deltas,
    "total_bsp_delta_round36": total_bsp - round36_start,
    "total_bsp_after_round36": total_bsp,
    "total_bsp_delta_percent": round((total_bsp - round36_start) / round36_start * 100, 4),
    "cumulative_delta_bytes": total_bsp - baseline,
    "cumulative_delta_percent": round((total_bsp - baseline) / baseline * 100, 4),
    "install_json": "reports/all_maps_detail_round36_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round36_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round36_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round36_20261123.json",
    "candidates_json": "reports/all_maps_detail_round36_candidates_20261123.json",
    "smoke_log": smoke,
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round36_m2_table_a.png",
        "reports/walk_run/round36_m2_table_b.png",
        "reports/walk_run/round36_m3_mailbox_a.png",
        "reports/walk_run/round36_m3_mailbox_b.png",
        "reports/walk_run/round36_maze_newspaper_a.png",
        "reports/walk_run/round36_maze_newspaper_b.png",
        "reports/walk_run/round36_i3_crate_a.png",
        "reports/walk_run/round36_i3_crate_b.png",
        "reports/walk_run/round36_contact_sheet.png",
    ],
    "discarded": [
        "reports/walk_run/round36_i3_crate_a.png 初版 1860 1520（路灯杆穿木箱）",
        "reports/walk_run/round36_i3_crate_b.png 初版 1860 1520（路灯杆压左侧）",
        "reports/walk_run/round36_m3_mailbox_a.png 初版 -2880 450（蓝色波纹板挡半屏）",
        "reports/walk_run/round36_m3_mailbox_a.png 二版 -2960 480（机位在波纹板内）",
        "reports/walk_run/round36_m2_table_a.png 初版 -2100 520（白墙占左半屏）",
    ],
    "i3_iterations": {
        "first": "1860 1520 z839.73，最近烧烤工具桶 90.0；实拍发现街灯杆 1849.07 1487.21 正好穿过木箱，环境与细节都不可用。",
        "second": "移到 1920 1450 z856.09，避开街灯杆；最近野餐桌 94.3，木箱在桌北侧草坡，机位 1900 1270 yaw92。",
    },
    "m3_camera_iterations": {
        "first": "-2880 450 yaw250，蓝色波纹板占右半屏。",
        "second": "-2960 480 yaw265，机位落在波纹板内部，整屏被挡住。",
        "third": "-2920 400 yaw245，邮筒居中、长椅与拖把桶同框，采用。",
    },
    "vpk": {
        "bytes": 52234029,
        "sha256": "F3940E020CCB60E7680F79A0F37EC2BE165A5F949916E9A2A680FBBA217B2104",
        "previous_bytes": 52204542,
        "previous_sha256": "CB5A06337A653A79FF28F5117130468FC4A986BC8F9D839A5B0240B39DB3A34E",
        "note": "island_c3 改动后重打海岛包；工作区/addons/pack 三包同哈希，包内三张 BSP 与工作区一致。",
    },
    "status": "4/4 smoke PASS；18 flags 全 true；落点终检 all_ok=true",
}

TOTAL.write_text(json.dumps(total, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("TOTAL", total["rounds"], total["total_added_props"], total_bsp, total["total_bsp_delta_percent"])
