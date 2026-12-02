# -*- coding: utf-8 -*-
"""把第二十一批结果并入总 JSON，并同步累计计数与终态体积。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PATH = ROOT / "reports" / "all_maps_details_final_20261122.json"

# 第二十一批四图安装后的精确字节数
MAP_BYTES = {
    "skyscraper_c1": 29004212,
    "skyscraper_c2": 33666854,
    "skyscraper_c3": 35485075,
    "maze_alone": 22690311,
}

d = json.loads(PATH.read_text(encoding="utf-8"))
d["generated_at"] = "2026-11-23T09:35:00+08:00"
d["rounds"] = 21
d["total_added_props"] = 118
d["total_bsp_size_final"] = 223837981
d["total_bsp_delta"] = 5398485
d["total_bsp_delta_percent"] = 2.4714

# 追加第二十一批 smoke 日志，保持原有列表顺序
smoke = "reports/walk_run/smoke_round21_20261123.log"
if smoke not in d["smoke_logs"]:
    d["smoke_logs"].append(smoke)

# 同步四图当前 BSP 体积，PVS 字段保持原值
for row in d["map_totals"]:
    if row["map"] in MAP_BYTES:
        row["bsp_bytes"] = MAP_BYTES[row["map"]]

d["round21"] = {
    "scope": "高楼广场撤离残迹 + 迷宫轮椅：skyscraper_c1/c2/c3 + maze_alone 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "skyscraper_c1",
            "target": "c1_detail_foodcart",
            "model": "models/props_fairgrounds/foodcart.mdl",
            "origin": "-1990 -2080 596.342",
            "yaw": 212,
            "classname": "prop_dynamic_override",
            "note": "广场东侧、出租车与电话亭之间约 165~200；米黄色封闭餐车/拖车，体量偏大，会遮住出租车一部分",
        },
        {
            "map": "skyscraper_c2",
            "target": "c2_detail_atm",
            "model": "models/props_unique/atm01.mdl",
            "origin": "1960 2130 357.549",
            "yaw": 301,
            "classname": "prop_dynamic_override",
            "note": "人行道报刊箱东侧约 148.7、断牌框西南；MINIBANK 屏幕/键盘/出钞口可读",
        },
        {
            "map": "skyscraper_c3",
            "target": "c3_detail_stopsign",
            "model": "models/props_street/stopsign01.mdl",
            "origin": "1400 2250 382.99",
            "yaw": 63,
            "classname": "prop_dynamic_override",
            "note": "广场西侧长椅旁约 150；红色八角 STOP 牌面朝东南机位，细长立杆贴地",
        },
        {
            "map": "maze_alone",
            "target": "maze_detail_wheelchair",
            "model": "models/props_unique/wheelchair01.mdl",
            "origin": "2100 2400 2.786",
            "yaw": 195,
            "classname": "prop_dynamic_override",
            "note": "绿长椅东侧 150、购物车北侧 150；蓝色废弃轮椅，轮子/扶手/座垫清楚",
        },
    ],
    "bsp_deltas": [
        {"map": "skyscraper_c1", "before": 28946627, "after": 29004212, "delta": 57585, "ent_before": 57251, "ent_after": 57572},
        {"map": "skyscraper_c2", "before": 33612916, "after": 33666854, "delta": 53938, "ent_before": 53620, "ent_after": 53926},
        {"map": "skyscraper_c3", "before": 35434217, "after": 35485075, "delta": 50858, "ent_before": 50537, "ent_after": 50851},
        {"map": "maze_alone", "before": 22625896, "after": 22690311, "delta": 64415, "ent_before": 64088, "ent_after": 64407},
    ],
    "total_bsp_delta_round21": 226796,
    "total_bsp_after_round21": 223837981,
    "total_bsp_delta_percent": 0.1014,
    "cumulative_delta_bytes": 5398485,
    "cumulative_delta_percent": 2.4714,
    "install_json": "reports/all_maps_detail_round21_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round21_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round21_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round21_20261123.json",
    "candidates_json": "reports/all_maps_detail_round21_candidates_20261123.json",
    "smoke_log": smoke,
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round21_c1_foodcart_a.png",
        "reports/walk_run/round21_c1_foodcart_b.png",
        "reports/walk_run/round21_c2_atm_a.png",
        "reports/walk_run/round21_c2_atm_b.png",
        "reports/walk_run/round21_c3_stopsign_a.png",
        "reports/walk_run/round21_c3_stopsign_b.png",
        "reports/walk_run/round21_maze_wheelchair_a.png",
        "reports/walk_run/round21_maze_wheelchair_b.png",
        "reports/walk_run/round21_details_contact_20261123.jpg",
    ],
    "discarded": [],
    "vpk": {
        "bytes": 51942533,
        "sha256": "E36B10BC5DE03565197C3498440070546AE5D1DB27FE39E2A99D61A809D7E3A3",
        "note": "第二十一批不动海岛，VPK 保持第十八批值；工作区/addons/pack 三包同哈希",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；第二十一批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。c1 餐车体量偏大，是本批唯一需要主观确认视觉接受度的道具。",
    "status": "4/4 smoke PASS；13 flags 全 true",
}

d["count_audit"] = {
    "detail_targets_in_vmf": 116,
    "non_detail_added_entities": 2,
    "non_detail_targets": ["c2_abandoned_taxi", "c3_abandoned_hatch"],
    "total_added_props": 118,
    "note": "116 个 detail targetname + c2 出租车、c3 掀背车 = 118；两台车为第一轮加入，命名不含 detail",
}

PATH.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"[WRITE] {PATH}")
print("rounds", d["rounds"], "props", d["total_added_props"], "final", d["total_bsp_size_final"], "delta", d["total_bsp_delta"], d["total_bsp_delta_percent"])
