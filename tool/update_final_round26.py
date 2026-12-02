# -*- coding: utf-8 -*-
"""把第二十六批写入 11 图总 JSON：更新总量、地图尺寸、smoke 列表与轮次记录。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"

data = json.loads(FINAL.read_text(encoding="utf-8"))
data["generated_at"] = "2026-11-23T14:55:00+08:00"
data["rounds"] = 26
data["total_added_props"] = 138
data["total_bsp_size_final"] = 225211029
data["total_bsp_delta"] = 6771533
data["total_bsp_delta_percent"] = round(6771533 / 218439496 * 100, 4)
data["total_pvs_bytes"] = 32439014
data["all_pvs_same"] = True
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True

# 更新四张地图的最终尺寸；PVS 与该图 SHA1 保持不变
updates = {
    "skyscraper_c2": (33775676, 3794675, "A11DAE0D33707AC8663BB1776C016AAF29EB44BE"),
    "skyscraper_c3": (35587753, 3901285, "2F332D0589C7E6F3686E8E6716A89A7AAA2D7555"),
    "metro_c1": (16667310, 4359469, "06C85AE5FFBF154A95A93EEEBC252ED13F47535C"),
    "island_c3": (10426102, 604206, "05B8A75C3C78912439DA40FA8944594BB4BFE648"),
}
for row in data["map_totals"]:
    if row["map"] in updates:
        row["bsp_bytes"], row["pvs_bytes"], row["pvs_sha1"] = updates[row["map"]]

if "reports/walk_run/smoke_round26_20261123.log" not in data["smoke_logs"]:
    data["smoke_logs"].append("reports/walk_run/smoke_round26_20261123.log")

data["count_audit"]["detail_targets_in_vmf"] = 136
data["count_audit"]["non_detail_added_entities"] = 2
data["count_audit"]["total_added_props"] = 138
data["count_audit"]["note"] = "136 个 detail targetname + c2 出租车、c3 掀背车 = 138；两台车为第一轮加入，命名不含 detail"

data["round26"] = {
    "scope": "广场休息角 + 站台报刊/海岛营地角：skyscraper_c2 / skyscraper_c3 / metro_c1 / island_c3 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "skyscraper_c2",
            "target": "c2_detail_bench",
            "model": "models/props_urban/bench001.mdl",
            "origin": "1720 2520 357.5",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场花坛西侧人行道，与原有绿色长椅成排、与翻倒行李箱相距约140，长椅组不再孤立在车行道",
        },
        {
            "map": "skyscraper_c3",
            "target": "c3_detail_table",
            "model": "models/props_urban/round_table001.mdl",
            "origin": "1540 2400 380.8",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场西南长椅东侧约140，白色圆桌与长椅组成露天休息角，桌面与桌腿完整可见",
        },
        {
            "map": "metro_c1",
            "target": "m1_detail_newsboxes",
            "model": "models/props_street/newspaper_dispensers.mdl",
            "origin": "-1060 -1010 -669.7",
            "yaw": 270,
            "classname": "prop_dynamic_override",
            "note": "站台清洁角拖把桶西北约120、木箱东南；四联报刊箱横排落在墙前约35、正面朝南，四格《The City Times》报箱完整可见，箱顶不嵌墙",
        },
        {
            "map": "island_c3",
            "target": "i3_detail_campchair2",
            "model": "models/props_urban/plastic_chair001.mdl",
            "origin": "1770 1540 833.5",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "海岛营地西侧、塑料冰桶西北约130；第三把白色塑料椅补进野餐桌/冰桶/火桶营地",
        },
    ],
    "bsp_deltas": [
        {"map": "skyscraper_c2", "before": 33721114, "after": 33775676, "delta": 54562, "ent_before": 54250, "ent_after": 54556},
        {"map": "skyscraper_c3", "before": 35536257, "after": 35587753, "delta": 51496, "ent_before": 51169, "ent_after": 51481},
        {"map": "metro_c1", "before": 16586102, "after": 16667310, "delta": 81208, "ent_before": 80870, "ent_after": 81198},
        {"map": "island_c3", "before": 10397575, "after": 10426102, "delta": 28527, "ent_before": 28199, "ent_after": 28518},
    ],
    "total_bsp_delta_round26": 215793,
    "total_bsp_after_round26": 225211029,
    "total_bsp_delta_percent": 0.0959,
    "cumulative_delta_bytes": 6771533,
    "cumulative_delta_percent": data["total_bsp_delta_percent"],
    "install_json": "reports/all_maps_detail_round26_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round26_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round26_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round26_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round26_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round26_c2_bench2_a.png",
        "reports/walk_run/round26_c2_bench2_b.png",
        "reports/walk_run/round26_c3_table2_a.png",
        "reports/walk_run/round26_c3_table2_b.png",
        "reports/walk_run/round26_m1_newsboxes_final_a.png",
        "reports/walk_run/round26_m1_newsboxes_final_b.png",
        "reports/walk_run/round26_i3_campchair_a.png",
        "reports/walk_run/round26_i3_campchair_b.png",
        "reports/walk_run/round26_contact_sheet.png",
    ],
    "discarded": [
        "reports/walk_run/round26_c2_bench_a.png",
        "reports/walk_run/round26_c2_bench_b.png",
        "reports/walk_run/round26_c3_table_a.png",
        "reports/walk_run/round26_c3_table_b.png",
        "reports/walk_run/round26_m1_newsboxes_a.png",
        "reports/walk_run/round26_m1_newsboxes_b.png",
        "reports/walk_run/round26_m1_newsboxes2_a.png",
        "reports/walk_run/round26_m1_newsboxes2_b.png",
        "reports/walk_run/round26_m1_newsboxes3_a.png",
        "reports/walk_run/round26_m1_newsboxes3_b.png",
        "reports/walk_run/round26_m1_newsboxes4_b.png",
        "reports/walk_run/round26_m1_newsboxes5_a.png",
        "reports/walk_run/round26_m2_suitcase_a.png",
        "reports/walk_run/round26_m2_suitcase_b.png",
        "reports/walk_run/round26_m2_suitcase2_a.png",
        "reports/walk_run/round26_m2_suitcase2_b.png",
        "reports/walk_run/round26_m2_suitcase3_a.png",
        "reports/walk_run/round26_m2_suitcase3_b.png",
        "reports/walk_run/round26_m3_suitcase2_a.png",
        "reports/walk_run/round26_m3_suitcase2_b.png",
        "reports/walk_run/round26_m3_suitcase3_a.png",
        "reports/walk_run/round26_m3_suitcase3_b.png",
    ],
    "vpk": {
        "bytes": 51971060,
        "sha256": "0978B6B7C0FA217AF382FC57D82F496B6E5F65494B035447142AC809C4A994D1",
        "note": "第二十六批改动 island_c3，已重打 island_campaign.vpk；工作区/addons/pack 三包同哈希",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；第二十六批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。m1 终检发现箱顶嵌墙后由 -960 南移到 -1010，并重新干净单次重装；m2/m3 试拍失败已回滚。",
    "status": "4/4 smoke PASS；13 flags 全 true",
}

FINAL.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(FINAL)
print(data["total_bsp_size_final"], data["total_bsp_delta"], data["total_bsp_delta_percent"], data["count_audit"]["detail_targets_in_vmf"])
