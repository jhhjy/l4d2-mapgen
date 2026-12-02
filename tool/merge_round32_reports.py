# -*- coding: utf-8 -*-
"""把第三十二批合并进总表 JSON，并把安装计划里的环境机位回写为最终实拍机位。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TOTAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round32_verify_20261123.json"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round32_20261123.json"

# 合并前先留一份 round31 口径，便于回滚校对。
backup = TOTAL.with_suffix(".json.before-round32")
if not backup.exists():
    shutil.copy2(TOTAL, backup)

total = json.loads(TOTAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

# 顶层总量、轮次、实体数与 smoke 日志全部推进到第三十二批。
total["generated_at"] = "2026-11-23T20:35:00+08:00"
total["rounds"] = 32
total["total_added_props"] = 162
total["total_bsp_size_final"] = 226715878
total["total_bsp_delta"] = 8276382
total["total_bsp_delta_percent"] = 3.7889
total["total_pvs_bytes"] = 32439014
total["all_pvs_same"] = True
total["all_smoke_pass"] = True
total["all_game_copies_same"] = True
total["map_totals"] = verify["map_totals"]
if "reports/walk_run/smoke_round32_20261123.log" not in total["smoke_logs"]:
    total["smoke_logs"] = total["smoke_logs"] + ["reports/walk_run/smoke_round32_20261123.log"]

# detail 计数复核：160 个 detail + 第一轮两台旧车 = 162。
total["count_audit"] = {
    "detail_targets_in_vmf": 160,
    "non_detail_added_entities": 2,
    "non_detail_targets": ["c2_abandoned_taxi", "c3_abandoned_hatch"],
    "total_added_props": 162,
    "note": "160 个 detail targetname + c2 出租车、c3 掀背车 = 162；两台车为第一轮加入，命名不含 detail",
}

total["round32"] = {
    "scope": "城市日常：skyscraper_c1 / skyscraper_c2 / skyscraper_c3 / metro_c1 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "skyscraper_c1",
            "target": "c1_detail_cafechair",
            "model": "models/props_urban/plastic_chair001.mdl",
            "origin": "-2480 -2120 597.237686",
            "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "花坛南侧铺装地面、木箱西北约140，补一把白塑料椅并朝向花坛；v1 红扶手椅被花坛挡、v2 仍在花坛内侧，v3 移到花坛南侧后脚不再踩进花坛土里",
        },
        {
            "map": "skyscraper_c2",
            "target": "c2_detail_streetchair",
            "model": "models/props_interiors/chair01.mdl",
            "origin": "1510 1930 399.75684",
            "yaw": 180,
            "classname": "prop_dynamic_override",
            "note": "废弃出租车西侧约120，补一把遗落木椅并朝向出租车；v1 塑料水壶只有22cm高、像土黄色方块，v2 换木椅后在街面上可读",
        },
        {
            "map": "skyscraper_c3",
            "target": "c3_detail_teddy",
            "model": "models/props_interiors/teddy_bear.mdl",
            "origin": "1290 2050 381.472549",
            "yaw": 180,
            "classname": "prop_dynamic_override",
            "note": "广场喷泉西侧约120，补一只玩具熊并朝向镜头，做撤离时遗落的生活物；v2 压低细节机位后不再被 HUD 底栏挡住",
        },
        {
            "map": "metro_c1",
            "target": "m1_detail_linepost",
            "model": "models/props_unique/airport/line_post.mdl",
            "origin": "-1230 -1140 -663.264539",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "候车长椅东侧约81，补一根机场排队柱，暗示候车队列；v1 饮水机白瓶过曝，v2 换排队柱后柱身、圆底座和长椅关系清楚",
        },
    ],
    "bsp_deltas": [
        {"map": "skyscraper_c1", "before": 29296880, "after": 29356355, "delta": 59475, "ent_before": 59152, "ent_after": 59475},
        {"map": "skyscraper_c2", "before": 33885738, "after": 33941241, "delta": 55503, "ent_before": 55178, "ent_after": 55497},
        {"map": "skyscraper_c3", "before": 35691682, "after": 35744126, "delta": 52444, "ent_before": 52114, "ent_after": 52430},
        {"map": "metro_c1", "before": 16830696, "after": 16912876, "delta": 82180, "ent_before": 81848, "ent_after": 82172},
    ],
    "total_bsp_delta_round32": 249602,
    "total_bsp_after_round32": 226715878,
    "total_bsp_delta_percent": 0.1102,
    "cumulative_delta_bytes": 8276382,
    "cumulative_delta_percent": 3.7889,
    "install_json": "reports/all_maps_detail_round32_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round32_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round32_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round32_20261123.json",
    "candidates_json": "reports/all_maps_detail_round32_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round32_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round32_c1_cafechair_env4_a.png",
        "reports/walk_run/round32_c1_cafechair_final_b.png",
        "reports/walk_run/round32_c2_streetchair_final_a.png",
        "reports/walk_run/round32_c2_streetchair_final_b.png",
        "reports/walk_run/round32_c3_teddy_final_a.png",
        "reports/walk_run/round32_c3_teddy_final_b.png",
        "reports/walk_run/round32_m1_linepost_env3_a.png",
        "reports/walk_run/round32_m1_linepost_final_b.png",
        "reports/walk_run/round32_contact_sheet.png",
    ],
    "discarded": [
        "reports/walk_run/round32_c1_cafechair_a.png",
        "reports/walk_run/round32_c1_cafechair_b.png",
        "reports/walk_run/round32_c1_cafechair_diag_a.png",
        "reports/walk_run/round32_c1_cafechair_diag_b.png",
        "reports/walk_run/round32_c1_cafechair_v2_a.png",
        "reports/walk_run/round32_c1_cafechair_v2_b.png",
        "reports/walk_run/round32_c1_cafechair_final_a.png",
        "reports/walk_run/round32_c1_cafechair_env2_a.png",
        "reports/walk_run/round32_c1_cafechair_env3_a.png",
        "reports/walk_run/round32_c2_waterjug_a.png",
        "reports/walk_run/round32_c2_waterjug_b.png",
        "reports/walk_run/round32_c2_waterjug2_a.png",
        "reports/walk_run/round32_c2_waterjug2_b.png",
        "reports/walk_run/round32_c2_streetchair_a.png",
        "reports/walk_run/round32_c3_teddy_a.png",
        "reports/walk_run/round32_c3_teddy_b.png",
        "reports/walk_run/round32_m1_watercooler_a.png",
        "reports/walk_run/round32_m1_watercooler_b.png",
        "reports/walk_run/round32_m1_linepost_a.png",
        "reports/walk_run/round32_m1_linepost_final_a.png",
        "reports/walk_run/round32_m1_linepost_env2_a.png",
        "reports/walk_run/round32_m1_linepost_env4_a.png",
    ],
    "vpk": {
        "bytes": 52088410,
        "sha256": "9C5DCA7A3318A0C4592B1FDE877B67120E26EE7F53BD9FFC4B960496D4D62D73",
        "note": "本批只改四张市区 loose BSP，不动海岛；island_campaign.vpk 保持第三十一批终态 52,088,410 B / SHA256 9C5DCA7A…，工作区/addons/pack 三包同哈希，包内三张 BSP 与工作区一致",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；四图 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。v1 的 c1 红扶手椅被花坛挡、c2 水壶太小像土块、m1 饮水机白瓶过曝；v2 换白塑料椅/木椅/排队柱，c1 仍踩进花坛；v3 只把 c1 移到花坛南侧 -2480 -2120 后重装。终版 c1/m1 环境机位因原机位有静止尸体/人物入画，分别改为 -2530 -2300 650 18 90 与 -1120 -1000 -610 18 218；shot_details.ps1 新增 bind 6 和截图前再按 7，c2 环境双枪视图已消失。",
    "status": "4/4 smoke PASS；16 flags 全 true",
}

TOTAL.write_text(json.dumps(total, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# plan 的环境机位按最终成片回写；细节机位保持不变。
plan = json.loads(PLAN.read_text(encoding="utf-8"))
plan["maps"]["skyscraper_c1"]["camera"] = {"pos": "-2530 -2300 650", "pitch": 18, "yaw": 90}
plan["maps"]["metro_c1"]["camera"] = {"pos": "-1120 -1000 -610", "pitch": 18, "yaw": 218}
PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print("TOTAL", total["rounds"], total["total_added_props"], total["total_bsp_size_final"], total["total_bsp_delta_percent"])
print("PLAN cameras updated")
