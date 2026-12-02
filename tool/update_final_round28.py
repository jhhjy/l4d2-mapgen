# -*- coding: utf-8 -*-
"""把第二十八批写入 11 图总 JSON：更新总量、地图尺寸、smoke 列表与轮次记录。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"

data = json.loads(FINAL.read_text(encoding="utf-8"))
data["generated_at"] = "2026-11-23T16:55:00+08:00"
data["rounds"] = 28
data["total_added_props"] = 146
data["total_bsp_size_final"] = 225758972
data["total_bsp_delta"] = 7319476
data["total_bsp_delta_percent"] = round(7319476 / 218439496 * 100, 4)
data["total_pvs_bytes"] = 32439014
data["all_pvs_same"] = True
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True

# 更新四张地图的最终尺寸；PVS 与该图 SHA1 保持不变
updates = {
    "skyscraper_c2": (33830553, 3794675, "A11DAE0D33707AC8663BB1776C016AAF29EB44BE"),
    "skyscraper_c3": (35639558, 3901285, "2F332D0589C7E6F3686E8E6716A89A7AAA2D7555"),
    "metro_c1": (16748841, 4359469, "06C85AE5FFBF154A95A93EEEBC252ED13F47535C"),
    "maze_alone": (22951120, 2135328, "7E5EB64D03E828855FB848AF3E855AE72F332532"),
}
for row in data["map_totals"]:
    if row["map"] in updates:
        row["bsp_bytes"], row["pvs_bytes"], row["pvs_sha1"] = updates[row["map"]]

if "reports/walk_run/smoke_round28_20261123.log" not in data["smoke_logs"]:
    data["smoke_logs"].append("reports/walk_run/smoke_round28_20261123.log")

data["count_audit"]["detail_targets_in_vmf"] = 144
data["count_audit"]["non_detail_added_entities"] = 2
data["count_audit"]["total_added_props"] = 146
data["count_audit"]["note"] = "144 个 detail targetname + c2 出租车、c3 掀背车 = 146；两台车为第一轮加入，命名不含 detail"

data["round28"] = {
    "scope": "广场长椅烟灰柱 + 圆桌旁塑料椅 + 站台报刊补货堆 + 迷宫撤离蒙布堆：skyscraper_c2 / skyscraper_c3 / metro_c1 / maze_alone 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "skyscraper_c2",
            "target": "c2_detail_ashtray",
            "model": "models/props_urban/ashtray_stand001.mdl",
            "origin": "1720 2650 356.75",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场北侧长椅群前方约130的步道边，烟灰柱作为长椅区配套街具，西侧环境机位可同框长椅",
        },
        {
            "map": "skyscraper_c3",
            "target": "c3_detail_chair",
            "model": "models/props_urban/plastic_chair001.mdl",
            "origin": "1600 2500 382.24",
            "yaw": 180,
            "classname": "prop_dynamic_override",
            "note": "露天圆桌东侧约117，白色塑料椅面向圆桌，补齐桌边座位；正面与近距东侧两机位均清楚",
        },
        {
            "map": "metro_c1",
            "target": "m1_detail_newspaperstack",
            "model": "models/props/cs_militia/newspaperstack01.mdl",
            "origin": "-1000 -1050 -670.3",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "四联报刊箱东南约72，一摞待投报纸，与四联报刊箱组成补货角；近景能看清报头折面",
        },
        {
            "map": "maze_alone",
            "target": "maze_detail_tarp",
            "model": "models/props_misc/standing_tarp_tall.mdl",
            "origin": "1450 1950 0.675",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场西北空地与垃圾箱相距约206，白色蒙布覆盖的杂物堆，作为撤离遗留；走廊只有唯一有效机位，另补细节裁切",
        },
    ],
    "bsp_deltas": [
        {"map": "skyscraper_c2", "before": 33775676, "after": 33830553, "delta": 54877, "ent_before": 54556, "ent_after": 54873},
        {"map": "skyscraper_c3", "before": 35587753, "after": 35639558, "delta": 51805, "ent_before": 51481, "ent_after": 51798},
        {"map": "metro_c1", "before": 16667310, "after": 16748841, "delta": 81531, "ent_before": 81198, "ent_after": 81529},
        {"map": "maze_alone", "before": 22885445, "after": 22951120, "delta": 65675, "ent_before": 65349, "ent_after": 65664},
    ],
    "total_bsp_delta_round28": 253888,
    "total_bsp_after_round28": 225758972,
    "total_bsp_delta_percent": 0.1126,
    "cumulative_delta_bytes": 7319476,
    "cumulative_delta_percent": data["total_bsp_delta_percent"],
    "install_json": "reports/all_maps_detail_round28_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round28_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round28_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round28_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round28_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round28_c2_ashtray2_a.png",
        "reports/walk_run/round28_c2_ashtray2_b.png",
        "reports/walk_run/round28_c3_chair2_a.png",
        "reports/walk_run/round28_c3_chair5_a.png",
        "reports/walk_run/round28_m1_newsstack2_a.png",
        "reports/walk_run/round28_m1_newsstack3_b.png",
        "reports/walk_run/round28_maze_tarp_b.png",
        "reports/walk_run/round28_maze_tarp_detail.png",
        "reports/walk_run/round28_contact_sheet.png",
    ],
    "discarded": [
        "reports/walk_run/round28_c2_ashtray_a.png",
        "reports/walk_run/round28_c2_ashtray_b.png",
        "reports/walk_run/round28_c3_chair_a.png",
        "reports/walk_run/round28_c3_chair_b.png",
        "reports/walk_run/round28_c3_chair2_b.png",
        "reports/walk_run/round28_c3_chair3_a.png",
        "reports/walk_run/round28_c3_chair4_a.png",
        "reports/walk_run/round28_m1_newsstack_a.png",
        "reports/walk_run/round28_m1_newsstack_b.png",
        "reports/walk_run/round28_m1_newsstack3_a.png",
        "reports/walk_run/round28_maze_tarp_a.png",
        "reports/walk_run/round28_maze_tarp2_a.png",
        "reports/walk_run/round28_maze_tarp3_a.png",
        "reports/walk_run/round28_maze_tarp4_a.png",
        "reports/walk_run/round28_maze_tarp5_a.png",
        "reports/walk_run/round28_maze_tarp6_a.png",
        "reports/walk_run/round28_maze_tarp7_a.png",
        "reports/walk_run/round28_maze_tarp8_a.png",
    ],
    "vpk": {
        "bytes": 51971060,
        "sha256": "0978B6B7C0FA217AF382FC57D82F496B6E5F65494B035447142AC809C4A994D1",
        "note": "第二十八批未改海岛，island_campaign.vpk 保持第二十六批终态；工作区/addons/pack 三包同哈希",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；第二十八批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。实拍阶段发现 setang 俯仰角符号与上一批记录相反，负值为抬头；c2/c3/m1 改用正俯角重拍。maze 受走廊 playerclip/mapfix 限制只有 1650 1950 40 一个有效机位，第二张为同一终版帧的细节裁切。",
    "status": "4/4 smoke PASS；13 flags 全 true",
}

FINAL.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(FINAL)
print(data["total_bsp_size_final"], data["total_bsp_delta"], data["total_bsp_delta_percent"], data["count_audit"]["detail_targets_in_vmf"])
