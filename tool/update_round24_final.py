# -*- coding: utf-8 -*-
"""把第二十四批结果合并进 11 图总 JSON，并同步更新总量、计数与 smoke 日志。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round24_verify_20261123.json"
INSTALL = ROOT / "reports" / "all_maps_detail_round24_install_20261123.json"

data = json.loads(FINAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))
install = json.loads(INSTALL.read_text(encoding="utf-8"))

data["generated_at"] = "2026-11-23T12:40:00+08:00"
data["rounds"] = 24
data["total_added_props"] = 130
data["total_bsp_size_final"] = 224702444
data["total_bsp_delta"] = 6262948
data["total_bsp_delta_percent"] = 2.8671

data["smoke_logs"].append("reports/walk_run/smoke_round24_20261123.log")

latest = {m["map"]: m for m in verify["map_totals"]}
for item in data["map_totals"]:
    if item["map"] in ("skyscraper_c1", "skyscraper_c2", "skyscraper_c3", "metro_c1"):
        item.update(latest[item["map"]])

data["count_audit"]["detail_targets_in_vmf"] = 128
data["count_audit"]["total_added_props"] = 130
data["count_audit"]["note"] = "128 个 detail targetname + c2 出租车、c3 掀背车 = 130；两台车为第一轮加入，命名不含 detail"

data["round24"] = {
    "scope": "高楼三图街角服务设施 + 地铁站台饮料冷柜：skyscraper_c1/c2/c3 + metro_c1 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "skyscraper_c1",
            "target": "c1_detail_cafetable",
            "model": "models/props_urban/round_table001.mdl",
            "origin": "-2400 -1950 595.75",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场前景、绿色长椅西北约 144；露天圆桌放在花坛与长椅之间",
        },
        {
            "map": "skyscraper_c2",
            "target": "c2_detail_snackmachine",
            "model": "models/props_equipment/snack_machine.mdl",
            "origin": "1880 1970 376.5",
            "yaw": 270,
            "classname": "prop_dynamic_override",
            "note": "街角 ATM 西南、木托盘约 140；零食售货机正面朝西，零食排可见",
        },
        {
            "map": "skyscraper_c3",
            "target": "c3_detail_icemachine",
            "model": "models/props_urban/ice_machine001.mdl",
            "origin": "1790 2050 380.75",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场东北、旧垃圾箱约 140；制冰机正面 ICE 字样可读，旁边是喷泉与 STOP 牌",
        },
        {
            "map": "metro_c1",
            "target": "m1_detail_cooler",
            "model": "models/props_equipment/cooler.mdl",
            "origin": "-1300 -970 -669.46",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "站台蓝色长椅西侧约 130、拖把桶西侧约 130；玻璃门饮料冷柜放在长椅与清洁角之间",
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
    "total_bsp_delta_round24": 244537,
    "total_bsp_after_round24": 224702444,
    "total_bsp_delta_percent": 0.1089,
    "cumulative_delta_bytes": 6262948,
    "cumulative_delta_percent": 2.8671,
    "install_json": "reports/all_maps_detail_round24_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round24_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round24_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round24_20261123.json",
    "candidates_json": "reports/all_maps_detail_round24_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round24_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round24_c1_cafetable_final_a.png",
        "reports/walk_run/round24_c1_cafetable_final_b.png",
        "reports/walk_run/round24_c2_snackmachine_final_a.png",
        "reports/walk_run/round24_c2_snackmachine_final_b.png",
        "reports/walk_run/round24_c3_icemachine_final_a.png",
        "reports/walk_run/round24_c3_icemachine_final_b.png",
        "reports/walk_run/round24_m1_cooler_final_a.png",
        "reports/walk_run/round24_m1_cooler_final_b.png",
        "reports/walk_run/round24_details_contact_20261123.jpg",
    ],
    "discarded": [
        "reports/walk_run/round24_c1_cafetable_a.png",
        "reports/walk_run/round24_c1_cafetable_b.png",
        "reports/walk_run/round24_c1_cafetable2_b.png",
        "reports/walk_run/round24_c2_snackmachine_a.png",
        "reports/walk_run/round24_c2_snackmachine_b.png",
        "reports/walk_run/round24_c2_snackmachine2_a.png",
        "reports/walk_run/round24_c2_snackmachine2_b.png",
        "reports/walk_run/round24_c3_icemachine_a.png",
        "reports/walk_run/round24_c3_icemachine_b.png",
        "reports/walk_run/round24_m1_watercooler_a.png",
        "reports/walk_run/round24_m1_watercooler_b.png",
        "reports/walk_run/round24_m1_cooler_a.png",
        "reports/walk_run/round24_m1_cooler_b.png",
        "reports/walk_run/round24_m1_cooler_cam_a.png",
        "reports/walk_run/round24_m1_cooler_cam2_a.png",
    ],
    "vpk": {
        "bytes": 51942533,
        "sha256": "E36B10BC5DE03565197C3498440070546AE5D1DB27FE39E2A99D61A809D7E3A3",
        "note": "第二十四批不动海岛，VPK 保持第十八批值；工作区/addons/pack 三包同哈希",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；第二十四批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。试拍期移动与换模型已回滚，最终为干净单次重装。",
    "status": "4/4 smoke PASS；13 flags 全 true",
}

FINAL.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"[WRITE] {FINAL}")
print(f"rounds={data['rounds']} props={data['total_added_props']} total={data['total_bsp_size_final']} delta={data['total_bsp_delta']} pct={data['total_bsp_delta_percent']}")
