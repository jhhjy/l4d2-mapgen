# -*- coding: utf-8 -*-
"""把第二十七批写入 11 图总 JSON：更新总量、地图尺寸、smoke 列表与轮次记录。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"

data = json.loads(FINAL.read_text(encoding="utf-8"))
data["generated_at"] = "2026-11-23T15:57:00+08:00"
data["rounds"] = 27
data["total_added_props"] = 142
data["total_bsp_size_final"] = 225505084
data["total_bsp_delta"] = 7065588
data["total_bsp_delta_percent"] = round(7065588 / 218439496 * 100, 4)
data["total_pvs_bytes"] = 32439014
data["all_pvs_same"] = True
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True

# 更新四张地图的最终尺寸；PVS 与该图 SHA1 保持不变
updates = {
    "skyscraper_c1": (29237713, 2800509, "66824D2692D4717DE72F655EA8E439FD6F39BFE6"),
    "metro_c2": (23809089, 6752419, "C702489F5622208A493FF5020FA6BD3688934BD5"),
    "metro_c3": (22707581, 5438216, "F276BA4157646BD83F6425485D5CE3180624219F"),
    "maze_alone": (22885445, 2135328, "7E5EB64D03E828855FB848AF3E855AE72F332532"),
}
for row in data["map_totals"]:
    if row["map"] in updates:
        row["bsp_bytes"], row["pvs_bytes"], row["pvs_sha1"] = updates[row["map"]]

if "reports/walk_run/smoke_round27_20261123.log" not in data["smoke_logs"]:
    data["smoke_logs"].append("reports/walk_run/smoke_round27_20261123.log")

data["count_audit"]["detail_targets_in_vmf"] = 140
data["count_audit"]["non_detail_added_entities"] = 2
data["count_audit"]["total_added_props"] = 142
data["count_audit"]["note"] = "140 个 detail targetname + c2 出租车、c3 掀背车 = 142；两台车为第一轮加入，命名不含 detail"

data["round27"] = {
    "scope": "站台行李车/售货机 + 高楼广场邮筒 + 迷宫保洁点：metro_c2 / metro_c3 / skyscraper_c1 / maze_alone 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "metro_c2",
            "target": "m2_detail_luggagecart",
            "model": "models/props_interiors/hotel_cart.mdl",
            "origin": "-1950 200 -664.5",
            "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "站台长椅东侧约104的开阔地面，行李推车横向停靠，旁边就是候车长椅，两机位实拍完整可见",
        },
        {
            "map": "metro_c3",
            "target": "m3_detail_vending",
            "model": "models/props_office/vending_machine01.mdl",
            "origin": "-1950 450 -670.5",
            "yaw": 225,
            "classname": "prop_dynamic_override",
            "note": "站台东侧木料手推车东侧约134，售货机正面朝西北，贴墙摆放，正面饮料图案清楚",
        },
        {
            "map": "skyscraper_c1",
            "target": "c1_detail_mailbox",
            "model": "models/props_street/mail_dropbox.mdl",
            "origin": "-1760 -1940 595.65",
            "yaw": 120,
            "classname": "prop_dynamic_override",
            "note": "广场东南、出租车西北约146，蓝色邮筒立在车旁空地，近景能看清投递口与信封标志",
        },
        {
            "map": "maze_alone",
            "target": "maze_detail_dumpster",
            "model": "models/props_junk/dumpster_2.mdl",
            "origin": "1650 2000 0.75",
            "yaw": 180,
            "classname": "prop_dynamic_override",
            "note": "招租广场西侧立柱下、纸箱堆东北约150；开口朝北面向广场，近拍能看清翻盖与箱门",
        },
    ],
    "bsp_deltas": [
        {"map": "metro_c2", "before": 23718081, "after": 23809089, "delta": 91008, "ent_before": 90673, "ent_after": 90993},
        {"map": "metro_c3", "before": 22628732, "after": 22707581, "delta": 78849, "ent_before": 78524, "ent_after": 78845},
        {"map": "skyscraper_c1", "before": 29178867, "after": 29237713, "delta": 58846, "ent_before": 58515, "ent_after": 58833},
        {"map": "maze_alone", "before": 22820093, "after": 22885445, "delta": 65352, "ent_before": 65037, "ent_after": 65349},
    ],
    "total_bsp_delta_round27": 294055,
    "total_bsp_after_round27": 225505084,
    "total_bsp_delta_percent": 0.1306,
    "cumulative_delta_bytes": 7065588,
    "cumulative_delta_percent": data["total_bsp_delta_percent"],
    "install_json": "reports/all_maps_detail_round27_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round27_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round27_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round27_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round27_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round27_m2_luggagecart5_final_a.png",
        "reports/walk_run/round27_m2_luggagecart5_final_b.png",
        "reports/walk_run/round27_m3_vending2_b.png",
        "reports/walk_run/round27_m3_vending3_b.png",
        "reports/walk_run/round27_c1_mailbox_a.png",
        "reports/walk_run/round27_c1_mailbox_b.png",
        "reports/walk_run/round27_maze_dumpster3_a.png",
        "reports/walk_run/round27_maze_dumpster3_b.png",
        "reports/walk_run/round27_contact_sheet.png",
    ],
    "discarded": [
        "reports/walk_run/round27_m2_luggagecart_a.png",
        "reports/walk_run/round27_m2_luggagecart_b.png",
        "reports/walk_run/round27_m2_luggagecart2_a.png",
        "reports/walk_run/round27_m2_luggagecart2_b.png",
        "reports/walk_run/round27_m2_luggagecart3_a.png",
        "reports/walk_run/round27_m2_luggagecart3_b.png",
        "reports/walk_run/round27_m3_vending_a.png",
        "reports/walk_run/round27_m3_vending_b.png",
        "reports/walk_run/round27_m3_vending2_a.png",
        "reports/walk_run/round27_m3_vending3_a.png",
        "reports/walk_run/round27_maze_dumpster_a.png",
        "reports/walk_run/round27_maze_dumpster_b.png",
        "reports/walk_run/round27_maze_dumpster2_a.png",
        "reports/walk_run/round27_maze_dumpster2_b.png",
    ],
    "vpk": {
        "bytes": 51971060,
        "sha256": "0978B6B7C0FA217AF382FC57D82F496B6E5F65494B035447142AC809C4A994D1",
        "note": "第二十七批未改海岛，island_campaign.vpk 保持第二十六批终态；工作区/addons/pack 三包同哈希",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；第二十七批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。m2 初版被柱体挡、m3 初版包围盒入墙，均换点后干净单次重装；迷宫垃圾箱由 yaw0 转 yaw180 露出箱门。",
    "status": "4/4 smoke PASS；13 flags 全 true",
}

FINAL.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(FINAL)
print(data["total_bsp_size_final"], data["total_bsp_delta"], data["total_bsp_delta_percent"], data["count_audit"]["detail_targets_in_vmf"])
