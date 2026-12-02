# -*- coding: utf-8 -*-
"""把第十批合并进总 JSON，更新汇总字段并追加 round10 明细。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
P = ROOT / "reports" / "all_maps_details_final_20261122.json"
data = json.loads(P.read_text(encoding="utf-8"))

data["generated_at"] = "2026-11-23T01:12:00+08:00"
data["rounds"] = 10
data["total_added_props"] = 75
data["total_bsp_size_pre_optimization"] = 218439496
data["total_bsp_size_final"] = 221729771
data["total_bsp_delta"] = 3290275
data["total_bsp_delta_percent"] = 1.5063
data["total_pvs_bytes"] = 32439014
data["all_pvs_same"] = True
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True
data["smoke_logs"] = data.get("smoke_logs", []) + [
    "reports/walk_run/smoke_round10_20261123.log"
]

sizes = {
    "island_c1": (7304309, 1015379),
    "island_c2": (7555442, 955663),
    "wheat_c1": (15086746, 681865),
}
for row in data["map_totals"]:
    if row["map"] in sizes:
        row["bsp_bytes"], row["pvs_bytes"] = sizes[row["map"]]

data["historical"]["round9"] = "7 图各补 1 件；c1/c3 伞桌实拍失败后改用 table_picnic 野餐桌"
data["historical"]["round9_json"] = "reports/all_maps_detail_round9_final_install_20261123.json"
data["historical"]["round10"] = "3 张小地图各补 1 件生活/营地道具；i1/wheat 烧烤架，i2 垃圾桶"
data["historical"]["round10_json"] = "reports/all_maps_detail_round10_install_20261123.json"

data["round10"] = {
    "scope": "island_c1 / island_c2 / wheat_c1 各补 1 件生活/营地道具；只改 ENTITIES",
    "new_entity_count": 3,
    "new_entities": [
        {
            "map": "island_c1",
            "target": "i1_detail_grill",
            "model": "models/props_interiors/bbq_grill.mdl",
            "origin": "1450 230 695.001",
            "yaw": 20,
            "classname": "prop_dynamic_override",
            "note": "野餐桌西侧约 150；实拍黑色带盖烤架完整，和野餐桌、油桶、木箱成营地组"
        },
        {
            "map": "island_c2",
            "target": "i2_detail_trashcan",
            "model": "models/props_interiors/trashcan01.mdl",
            "origin": "-1900 -1710 1212.975",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "营地北侧，离冰桶约 150；实拍浅色编织纹垃圾桶完整，周边较空但落点可读"
        },
        {
            "map": "wheat_c1",
            "target": "wheat_detail_grill",
            "model": "models/props_interiors/bbq_grill.mdl",
            "origin": "2490 1070 521.297",
            "yaw": 20,
            "classname": "prop_dynamic_override",
            "note": "午餐桌西侧约 150；实拍烤架+午餐桌成组，背景是麦田和农舍"
        },
    ],
    "bsp_deltas": [
        {"map": "island_c1", "before": 7275900, "after": 7304309, "delta": 28409},
        {"map": "island_c2", "before": 7529843, "after": 7555442, "delta": 25599},
        {"map": "wheat_c1", "before": 15051390, "after": 15086746, "delta": 35356},
    ],
    "install_json": "reports/all_maps_detail_round10_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round10_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round10_points_20261123.json",
    "candidates_json": "reports/all_maps_detail_round10_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round10_20261123.log",
    "smoke_passed": 3,
    "smoke_failed": 0,
    "contact": "reports/walk_run/round10_details_contact_20261123.jpg",
    "island_vpk": {
        "size": 51551935,
        "sha256": "BDFB82F420EFAB0920F3994DCBF052BE5FAB6C85572BE404CF993C004638E39E",
        "addon_same": True,
        "pack_same": True,
        "inner": {
            "maps/island_c1.bsp": {"size": 7304309, "sha1": "3449FD4610D12576186D88327C6633491B640C2E"},
            "maps/island_c2.bsp": {"size": 7555442, "sha1": "B53F44C386EF7A8EF829F2A4E9420C3C031B89FA"},
            "maps/island_c3.bsp": {"size": 10286663, "sha1": "E152DCAA190544C55B99DB7BCB614BECF649796E"},
        },
    },
    "screenshots": [
        "reports/walk_run/round10_i1_a.png",
        "reports/walk_run/round10_i2_a.png",
        "reports/walk_run/round10_wheatb_a.png",
    ],
    "alternate": [
        "reports/walk_run/round10_wheat_a.png",
    ],
    "note": "3 个新增实体全部 prop_dynamic_override / solid=0；第十批 smoke 3/3 PASS，PVS/几何/nav/碰撞未动。i2 的 trashcan01 是浅色编织纹理桶，不是金属桶。"
}

P.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(P)
