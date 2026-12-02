# -*- coding: utf-8 -*-
"""把第二十二批结果合并进 11 图总 JSON，并同步更新总量、计数与 smoke 日志。"""
from __future__ import annotations

import json
from pathlib import Path

# 总 JSON 与第二十二批终态校验文件路径
ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round22_verify_20261123.json"

# 读入总 JSON 与校验结果
data = json.loads(FINAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

# 顶层汇总字段：22 轮、122 件、224,144,060 B
data["generated_at"] = "2026-11-23T10:32:00+08:00"
data["rounds"] = 22
data["total_added_props"] = 122
data["total_bsp_size_final"] = 224144060
data["total_bsp_delta"] = 5704564
data["total_bsp_delta_percent"] = 2.6115

# 追加第二十二批 smoke 日志
data["smoke_logs"].append("reports/walk_run/smoke_round22_20261123.log")

# 用校验结果里的最新四图体积/PVS 覆盖 map_totals 对应项
latest = {m["map"]: m for m in verify["map_totals"]}
for item in data["map_totals"]:
    if item["map"] in ("metro_c1", "metro_c2", "metro_c3", "skyscraper_c1"):
        item.update(latest[item["map"]])

# 计数字段：120 个 detail target + 2 台旧车 = 122
data["count_audit"]["detail_targets_in_vmf"] = 120
data["count_audit"]["total_added_props"] = 122
data["count_audit"]["note"] = "120 个 detail targetname + c2 出租车、c3 掀背车 = 122；两台车为第一轮加入，命名不含 detail"

# 第二十二批完整记录
data["round22"] = {
    "scope": "地铁三图站台遗留物 + 高楼广场手推货车：metro_c1/c2/c3 + skyscraper_c1 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "metro_c1",
            "target": "m1_detail_hotelcart",
            "model": "models/props_interiors/hotel_cart.mdl",
            "origin": "-1500 -1000 -670.5",
            "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "站台候车区红椅西侧约 112、靠列车侧墙；黄色行李推车顺墙摆放，长轴朝东西",
        },
        {
            "map": "metro_c2",
            "target": "m2_detail_directory",
            "model": "models/props_mall/mall_directory.mdl",
            "origin": "-2400 310 -670.5",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "站台走廊北侧低墙前、蓝长椅东北约 94；面板朝南，Directory / liberty mall 完整可读",
        },
        {
            "map": "metro_c3",
            "target": "m3_detail_fountain",
            "model": "models/props_interiors/drinking_fountain.mdl",
            "origin": "-2160 330 -671.5",
            "yaw": 50,
            "classname": "prop_dynamic_override",
            "note": "站台行李堆东北约 149、蓝长椅西北约 149；公共饮水台立在主站台，出水口朝东南机位",
        },
        {
            "map": "skyscraper_c1",
            "target": "c1_detail_pushcart",
            "model": "models/props/de_prodigy/pushcart.mdl",
            "origin": "-2060 -1900 614.321",
            "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "出租车车头前、机场行李堆西南约 139；黄色车斗/黑色载物台/两轮清楚",
        },
    ],
    "bsp_deltas": [
        {
            "map": "metro_c1",
            "before": 16344432,
            "after": 16424672,
            "delta": 80240,
            "ent_before": 79920,
            "ent_after": 80240,
        },
        {
            "map": "metro_c2",
            "before": 23447009,
            "after": 23537053,
            "delta": 90044,
            "ent_before": 89713,
            "ent_after": 90029,
        },
        {
            "map": "metro_c3",
            "before": 22394098,
            "after": 22471990,
            "delta": 77892,
            "ent_before": 77554,
            "ent_after": 77878,
        },
        {
            "map": "skyscraper_c1",
            "before": 29004212,
            "after": 29062115,
            "delta": 57903,
            "ent_before": 57572,
            "ent_after": 57891,
        },
    ],
    "total_bsp_delta_round22": 306079,
    "total_bsp_after_round22": 224144060,
    "total_bsp_delta_percent": 0.1367,
    "cumulative_delta_bytes": 5704564,
    "cumulative_delta_percent": 2.6115,
    "install_json": "reports/all_maps_detail_round22_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round22_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round22_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round22_20261123.json",
    "candidates_json": "reports/all_maps_detail_round22_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round22_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round22_m1_hotelcart_final_a.png",
        "reports/walk_run/round22_m1_hotelcart_final_b.png",
        "reports/walk_run/round22_m2_directory_final_a.png",
        "reports/walk_run/round22_m2_directory_final_b.png",
        "reports/walk_run/round22_m3_fountain_final_a.png",
        "reports/walk_run/round22_m3_fountain_final_b.png",
        "reports/walk_run/round22_c1_pushcart_a.png",
        "reports/walk_run/round22_c1_pushcart_b.png",
        "reports/walk_run/round22_details_contact_20261123.jpg",
    ],
    "discarded": [
        "reports/walk_run/round22_m1_hotelcart_a.png",
        "reports/walk_run/round22_m1_hotelcart_b.png",
        "reports/walk_run/round22_m1_hotelcart_probe_a.png",
        "reports/walk_run/round22_m1_hotelcart_probe_b.png",
        "reports/walk_run/round22_m2_directory_a.png",
        "reports/walk_run/round22_m2_directory_b.png",
        "reports/walk_run/round22_m2_directory2_a.png",
        "reports/walk_run/round22_m2_directory2_b.png",
        "reports/walk_run/round22_m2_directory3_a.png",
        "reports/walk_run/round22_m2_directory3_b.png",
        "reports/walk_run/round22_m2_directory4_a.png",
        "reports/walk_run/round22_m2_directory4_b.png",
        "reports/walk_run/round22_m3_fountain_a.png",
        "reports/walk_run/round22_m3_fountain_b.png",
        "reports/walk_run/round22_m3_fountain2_a.png",
        "reports/walk_run/round22_m3_fountain2_b.png",
        "reports/walk_run/round22_m3_fountain3_a.png",
        "reports/walk_run/round22_m3_fountain3_b.png",
        "reports/walk_run/round22_m3_fountain4_a.png",
        "reports/walk_run/round22_m3_fountain4_b.png",
    ],
    "vpk": {
        "bytes": 51942533,
        "sha256": "E36B10BC5DE03565197C3498440070546AE5D1DB27FE39E2A99D61A809D7E3A3",
        "note": "第二十二批不动海岛，VPK 保持第十八批值；工作区/addons/pack 三包同哈希",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；第二十二批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。试拍期多次移动/翻转已回滚，最终为干净单次重装。",
    "status": "4/4 smoke PASS；13 flags 全 true",
}

# 写回格式化 JSON，保持中文可读
FINAL.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"[WRITE] {FINAL}")
print(f"rounds={data['rounds']} props={data['total_added_props']} total={data['total_bsp_size_final']}")
