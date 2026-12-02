# -*- coding: utf-8 -*-
"""把第三十批合并进总表 JSON，并把 plan 的相机字段改为最终实拍机位。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TOTAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round30_verify_20261123.json"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round30_20261123.json"

# 合并前先留一份 round29 口径，便于回滚校对。
backup = TOTAL.with_suffix(".json.before-round30")
if not backup.exists():
    shutil.copy2(TOTAL, backup)

total = json.loads(TOTAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

# 顶层总量、轮次、实体数与 smoke 日志全部推进到第三十批。
total["generated_at"] = "2026-11-23T18:15:00+08:00"
total["rounds"] = 30
total["total_added_props"] = 154
total["total_bsp_size_final"] = 226235650
total["total_bsp_delta"] = 7796154
total["total_bsp_delta_percent"] = 3.569
total["total_pvs_bytes"] = 32439014
total["all_pvs_same"] = True
total["all_smoke_pass"] = True
total["all_game_copies_same"] = True
total["map_totals"] = verify["map_totals"]
total["smoke_logs"] = total["smoke_logs"] + ["reports/walk_run/smoke_round30_20261123.log"]

# detail 计数复核：152 个 detail + 第一轮两台旧车 = 154。
total["count_audit"] = {
    "detail_targets_in_vmf": 152,
    "non_detail_added_entities": 2,
    "non_detail_targets": ["c2_abandoned_taxi", "c3_abandoned_hatch"],
    "total_added_props": 154,
    "note": "152 个 detail targetname + c2 出租车、c3 掀背车 = 154；两台车为第一轮加入，命名不含 detail",
}

total["round30"] = {
    "scope": "广场座椅与站台/营地保洁：skyscraper_c1 / skyscraper_c3 / metro_c1 / island_c2 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "skyscraper_c1",
            "target": "c1_detail_ashtray",
            "model": "models/props_urban/ashtray_stand001.mdl",
            "origin": "-2120 -2310 595.75",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场长椅与电话亭之间补烟灰柱，距长椅约82.5、电话亭约114，和ATM同框",
        },
        {
            "map": "skyscraper_c3",
            "target": "c3_detail_chair2",
            "model": "models/props_urban/plastic_chair001.mdl",
            "origin": "1480 2320 382.24",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "露天圆桌西北侧补第二把白椅，距圆桌约100、原有白椅约188，围成双人座位",
        },
        {
            "map": "metro_c1",
            "target": "m1_detail_trashcan",
            "model": "models/props_interiors/trashcan01.mdl",
            "origin": "-1380 -1050 -669.88",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "站台上层蓝色长椅东侧补室内垃圾桶，距红色候车椅约86、蓝色长椅约100",
        },
        {
            "map": "island_c2",
            "target": "i2_detail_trashcan2",
            "model": "models/props_urban/garbage_can002.mdl",
            "origin": "-1470 -1640 1197.19",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "野餐桌东北侧补金属垃圾桶，距野餐桌约136、第三把营地椅约198",
        },
    ],
    "bsp_deltas": [
        {"map": "skyscraper_c1", "before": 29237713, "after": 29296880, "delta": 59167, "ent_before": 58833, "ent_after": 59152},
        {"map": "skyscraper_c3", "before": 35639558, "after": 35691682, "delta": 52124, "ent_before": 51798, "ent_after": 52114},
        {"map": "metro_c1", "before": 16748841, "after": 16830696, "delta": 81855, "ent_before": 81529, "ent_after": 81848},
        {"map": "island_c2", "before": 7688249, "after": 7715769, "delta": 27520, "ent_before": 27193, "ent_after": 27513},
    ],
    "total_bsp_delta_round30": 220666,
    "total_bsp_after_round30": 226235650,
    "total_bsp_delta_percent": 0.0976,
    "cumulative_delta_bytes": 7796154,
    "cumulative_delta_percent": 3.569,
    "install_json": "reports/all_maps_detail_round30_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round30_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round30_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round30_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round30_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round30_c1_ashtray_e_a.png",
        "reports/walk_run/round30_c1_ashtray_b.png",
        "reports/walk_run/round30_c3_chair2_d_a.png",
        "reports/walk_run/round30_c3_chair2_d_b.png",
        "reports/walk_run/round30_m1_trashcan_a.png",
        "reports/walk_run/round30_m1_trashcan_c_a.png",
        "reports/walk_run/round30_i2_trashcan_a.png",
        "reports/walk_run/round30_i2_trashcan_b.png",
        "reports/walk_run/round30_contact_sheet.png",
    ],
    "discarded": [
        "reports/walk_run/round30_c1_ashtray_a.png",
        "reports/walk_run/round30_c1_ashtray_e_b.png",
        "reports/walk_run/round30_c3_chair2_a.png",
        "reports/walk_run/round30_c3_chair2_b.png",
        "reports/walk_run/round30_c3_chair2_c_a.png",
        "reports/walk_run/round30_c3_chair2_c_b.png",
        "reports/walk_run/round30_m1_trashcan_b.png",
        "reports/walk_run/round30_m1_trashcan_c_b.png",
    ],
    "vpk": {
        "bytes": 52028913,
        "sha256": "72F0CE6506D28FEC34ED9974E788AF77B186F10B9D978601188AE38A4D7DE332",
        "note": "第三十批海岛 c2 改图，island_campaign.vpk 由 52,001,393 增至 52,028,913，增量恰好等于 i2 BSP +27,520；工作区/addons/pack 三包同哈希，VPK 内三张 BSP 与工作区逐字节一致",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；四图 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。c3 初版距长椅63且地面低20，改到圆桌西北侧；m1 初版落到下层-748，改到站台上层；i2 初版 z 1213 会悬空约15，改 z 1197.19。实拍又补了 c1 南侧环境、c3 西侧双椅和 m1 东侧干净机位，避开餐车、皮卡、旧椅与队友遮挡。",
    "status": "4/4 smoke PASS；14 flags 全 true",
}

TOTAL.write_text(json.dumps(total, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# plan 的 camera/camera2 按最终采用的环境/细节机位回写，保留原始候选说明不动。
plan = json.loads(PLAN.read_text(encoding="utf-8"))
plan["maps"]["skyscraper_c1"]["camera"] = {"pos": "-2200 -2600 690", "pitch": 18, "yaw": 80}
plan["maps"]["skyscraper_c1"]["camera2"] = {"pos": "-2170 -2430 630", "pitch": 13, "yaw": 75}
plan["maps"]["skyscraper_c3"]["camera"] = {"pos": "1260 2300 430", "pitch": 15, "yaw": 5}
plan["maps"]["skyscraper_c3"]["camera2"] = {"pos": "1300 2350 420", "pitch": 13, "yaw": 5}
plan["maps"]["metro_c1"]["camera"] = {"pos": "-1550 -1050 -610", "pitch": 15, "yaw": 0}
plan["maps"]["metro_c1"]["camera2"] = {"pos": "-1180 -1050 -620", "pitch": 15, "yaw": 180}
PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print("TOTAL", total["rounds"], total["total_added_props"], total["total_bsp_size_final"], total["total_bsp_delta_percent"])
print("PLAN cameras updated")
