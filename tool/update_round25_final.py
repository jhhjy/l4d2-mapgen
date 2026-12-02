# -*- coding: utf-8 -*-
"""把第二十五批结果合并进 11 图总 JSON，并同步更新总量、计数与 smoke 日志。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round25_verify_20261123.json"
INSTALL = ROOT / "reports" / "all_maps_detail_round25_install_20261123.json"

data = json.loads(FINAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))
install = json.loads(INSTALL.read_text(encoding="utf-8"))

data["generated_at"] = "2026-11-23T13:45:00+08:00"
data["rounds"] = 25
data["total_added_props"] = 134
data["total_bsp_size_final"] = 224995236
data["total_bsp_delta"] = 6555740
data["total_bsp_delta_percent"] = 3.0013

data["smoke_logs"].append("reports/walk_run/smoke_round25_20261123.log")

latest = {m["map"]: m for m in verify["map_totals"]}
for item in data["map_totals"]:
    if item["map"] in ("skyscraper_c1", "metro_c2", "metro_c3", "maze_alone"):
        item.update(latest[item["map"]])

data["count_audit"]["detail_targets_in_vmf"] = 132
data["count_audit"]["total_added_props"] = 134
data["count_audit"]["note"] = "132 个 detail targetname + c2 出租车、c3 掀背车 = 134；两台车为第一轮加入，命名不含 detail"

data["round25"] = {
    "scope": "地铁站台值守角落 + 广场街具：skyscraper_c1 / metro_c2 / metro_c3 / maze_alone 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "skyscraper_c1",
            "target": "c1_detail_atm",
            "model": "models/props_unique/atm01.mdl",
            "origin": "-1890 -2240 596.55",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场东南、柱式电话亭东侧约 140；ATM 放在电话亭与餐车之间的服务角，正面朝南",
        },
        {
            "map": "metro_c2",
            "target": "m2_detail_phone",
            "model": "models/props_unique/airport/phone_booth_airport.mdl",
            "origin": "-2330 280 -670.5",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "站台商业亭南侧开阔走廊、绿色垃圾桶西北；公共电话亭，正面朝东",
        },
        {
            "map": "metro_c3",
            "target": "m3_detail_filecab",
            "model": "models/props_interiors/file_cabinet1_group.mdl",
            "origin": "-2330 270 -664.5",
            "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "失物招领角、棕色行李箱南侧约 114；文件柜正面朝南，紧邻站台边缘",
        },
        {
            "map": "maze_alone",
            "target": "maze_detail_hydrant",
            "model": "models/props_urban/fire_hydrant001.mdl",
            "origin": "2010 1980 0.75",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "东侧广场租售牌西南约 110；消防栓落在开阔铺装面，旁边是黑色租售牌",
        },
    ],
    "bsp_deltas": [
        {
            "map": r["map"],
            "before": r["bsp_before"],
            "after": r["bsp_after"],
            "delta": r["bsp_after"] - r["bsp_before"],
            "ent_before": r["ent_before"],
            "ent_after": r["ent_after"],
        }
        for r in install
    ],
    "total_bsp_delta_round25": 292792,
    "total_bsp_after_round25": 224995236,
    "total_bsp_delta_percent": 0.1303,
    "cumulative_delta_bytes": 6555740,
    "cumulative_delta_percent": 3.0013,
    "install_json": "reports/all_maps_detail_round25_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round25_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round25_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round25_20261123.json",
    "candidates_json": "reports/all_maps_detail_round25_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round25_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round25_c1_atm_final_a.png",
        "reports/walk_run/round25_c1_atm_final_b.png",
        "reports/walk_run/round25_m2_phone_final_a.png",
        "reports/walk_run/round25_m2_phone_final_b.png",
        "reports/walk_run/round25_m3_filecab_final_a.png",
        "reports/walk_run/round25_m3_filecab_final_b.png",
        "reports/walk_run/round25_maze_hydrant_final_a.png",
        "reports/walk_run/round25_maze_hydrant_final_b.png",
        "reports/walk_run/round25_details_contact_20261123.jpg",
    ],
    "discarded": [
        "reports/walk_run/round25_c1_atm_a.png",
        "reports/walk_run/round25_c1_atm_b.png",
        "reports/walk_run/round25_c1_atm2_a.png",
        "reports/walk_run/round25_c1_atm2_b.png",
        "reports/walk_run/round25_c1_atm3_a.png",
        "reports/walk_run/round25_c1_atm3_b.png",
        "reports/walk_run/round25_c1_atm4_a.png",
        "reports/walk_run/round25_c1_atm4_b.png",
        "reports/walk_run/round25_m2_arcade_a.png",
        "reports/walk_run/round25_m2_arcade_b.png",
        "reports/walk_run/round25_m2_arcade2_a.png",
        "reports/walk_run/round25_m2_arcade2_b.png",
        "reports/walk_run/round25_m2_arcade3_a.png",
        "reports/walk_run/round25_m2_arcade3_b.png",
        "reports/walk_run/round25_m2_arcade4_a.png",
        "reports/walk_run/round25_m2_arcade4_b.png",
        "reports/walk_run/round25_m2_arcade5_a.png",
        "reports/walk_run/round25_m2_arcade5_b.png",
        "reports/walk_run/round25_m2_phone_a.png",
        "reports/walk_run/round25_m2_phone_b.png",
        "reports/walk_run/round25_m2_phone2_a.png",
        "reports/walk_run/round25_m2_phone2_b.png",
        "reports/walk_run/round25_maze_hydrant_a.png",
        "reports/walk_run/round25_maze_hydrant_b.png",
        "reports/walk_run/round25_maze_hydrant2_a.png",
        "reports/walk_run/round25_maze_hydrant2_b.png",
        "reports/walk_run/round25_maze_hydrant3_a.png",
        "reports/walk_run/round25_maze_hydrant3_b.png",
    ],
    "vpk": {
        "bytes": 51942533,
        "sha256": "E36B10BC5DE03565197C3498440070546AE5D1DB27FE39E2A99D61A809D7E3A3",
        "note": "第二十五批不动海岛，VPK 保持第十八批值；工作区/addons/pack 三包同哈希",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；第二十五批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。试拍期换模型、移位与 plan 坐标回写均已回滚，最终为干净单次重装。",
    "status": "4/4 smoke PASS；13 flags 全 true",
}

FINAL.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"[WRITE] {FINAL}")
print(f"rounds={data['rounds']} props={data['total_added_props']} total={data['total_bsp_size_final']} delta={data['total_bsp_delta']} pct={data['total_bsp_delta_percent']}")
