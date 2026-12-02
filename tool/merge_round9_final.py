# -*- coding: utf-8 -*-
"""把第九批终态合并进总 JSON（只改汇总字段，不重写历史轮次）。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
P = ROOT / "reports" / "all_maps_details_final_20261122.json"
data = json.loads(P.read_text(encoding="utf-8"))

data["generated_at"] = "2026-11-23T00:45:00+08:00"
data["rounds"] = 9
data["total_added_props"] = 72
data["total_bsp_size_pre_optimization"] = 218439496
data["total_bsp_size_final"] = 221640407
data["total_bsp_delta"] = 3200911
data["total_bsp_delta_percent"] = 1.4653
data["total_pvs_bytes"] = 32439014
data["all_pvs_same"] = True
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True
data["smoke_logs"] = data.get("smoke_logs", []) + [
    "reports/walk_run/smoke_round9_final_20261123.log"
]

sizes = {
    "skyscraper_c1": (28775803, 2800509),
    "skyscraper_c2": (33505999, 3794675),
    "skyscraper_c3": (35333426, 3901285),
    "island_c1": (7275900, 1015379),
    "island_c2": (7529843, 955663),
    "island_c3": (10286663, 604206),
    "wheat_c1": (15051390, 681865),
}
for row in data["map_totals"]:
    if row["map"] in sizes:
        row["bsp_bytes"], row["pvs_bytes"] = sizes[row["map"]]

data["historical"]["round8"] = "10 图各补 1 件 + c1 换真正报刊架，共 9 新增 + 1 换模型"
data["historical"]["round8_json"] = "reports/all_maps_detail_round8_install_20261122.json"
data["historical"]["round9"] = "7 图各补 1 件；c1/c3 伞桌实拍失败后改用 table_picnic 野餐桌"
data["historical"]["round9_json"] = "reports/all_maps_detail_round9_final_install_20261123.json"

data["round9"] = {
    "scope": "7 图各补 1 件城市户外桌/破损路牌、海岛野餐桌/冰桶、农场午餐桌；只改 ENTITIES",
    "new_entity_count": 7,
    "new_entities": [
        {
            "map": "skyscraper_c1",
            "target": "c1_detail_picnic_table",
            "model": "models/props_interiors/table_picnic.mdl",
            "origin": "-2340 -2230 596.4992",
            "yaw": 20,
            "classname": "prop_dynamic_override",
            "note": "原计划 round_table_umbrella001 只渲染伞柱+底座，回退后改用已实拍确认完整的野餐桌"
        },
        {
            "map": "skyscraper_c2",
            "target": "c2_detail_broken_sign",
            "model": "models/props_street/sign_broken2_frame.mdl",
            "origin": "1900 2270 358.511",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "蓝色邮筒旁；实拍为无牌面的金属框骨架，按破损路牌框保留"
        },
        {
            "map": "skyscraper_c3",
            "target": "c3_detail_picnic_table",
            "model": "models/props_interiors/table_picnic.mdl",
            "origin": "1870 1900 381.4992",
            "yaw": 10,
            "classname": "prop_dynamic_override",
            "note": "街边长椅旁；原计划伞桌同 c1 失败，改用野餐桌"
        },
        {
            "map": "island_c1",
            "target": "i1_detail_picnic",
            "model": "models/props_interiors/table_picnic.mdl",
            "origin": "1570 140 702.928",
            "yaw": 20,
            "classname": "prop_dynamic_override",
            "note": "草地杂物堆西侧；木质桌面、两侧长凳、桌腿完整"
        },
        {
            "map": "island_c2",
            "target": "i2_detail_icechest",
            "model": "models/props_urban/plastic_icechest001.mdl",
            "origin": "-1780 -1800 1212.256",
            "yaw": 30,
            "classname": "prop_dynamic_override",
            "note": "营地火桶旁，白色冰桶完整贴地"
        },
        {
            "map": "island_c3",
            "target": "i3_detail_icechest",
            "model": "models/props_urban/plastic_icechest001.mdl",
            "origin": "1820 1660 841.564",
            "yaw": 30,
            "classname": "prop_dynamic_override",
            "note": "海岸轮胎旁，灰蓝色冰桶完整贴地"
        },
        {
            "map": "wheat_c1",
            "target": "wheat_detail_picnic",
            "model": "models/props_interiors/table_picnic.mdl",
            "origin": "2580 1190 520.499",
            "yaw": 20,
            "classname": "prop_dynamic_override",
            "note": "农场土路/木箱旁，午餐桌完整贴地"
        }
    ],
    "failed_model": {
        "model": "models/props_urban/round_table_umbrella001.mdl",
        "maps": ["skyscraper_c1", "skyscraper_c3"],
        "result": "实拍只显示伞柱和黑色底座，没有桌面/伞面；已回退 pre-round9 并改用 table_picnic",
        "bad_backup": "maps/_all_details_round9_backup_20261122/*.round9_pole.*"
    },
    "bsp_deltas": [
        {"map": "skyscraper_c1", "before": 28719492, "after": 28775803, "delta": 56311},
        {"map": "skyscraper_c2", "before": 33453018, "after": 33505999, "delta": 52981},
        {"map": "skyscraper_c3", "before": 35283518, "after": 35333426, "delta": 49908},
        {"map": "island_c1", "before": 7247807, "after": 7275900, "delta": 28093},
        {"map": "island_c2", "before": 7504574, "after": 7529843, "delta": 25269},
        {"map": "island_c3", "before": 10259732, "after": 10286663, "delta": 26931},
        {"map": "wheat_c1", "before": 15016350, "after": 15051390, "delta": 35040}
    ],
    "install_json": "reports/all_maps_detail_round9_final_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round9_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round9_points_20261122.json",
    "points_9b_json": "reports/all_maps_detail_round9b_points_20261122.json",
    "smoke_log": "reports/walk_run/smoke_round9_final_20261123.log",
    "smoke_passed": 7,
    "smoke_failed": 0,
    "island_vpk": {
        "size": 51497927,
        "sha256": "1F65A6B35296BC2CB004A8F38115B9E848139364889E78A0DBB160776C469A61",
        "addon_same": True,
        "pack_same": True,
        "inner": {
            "maps/island_c1.bsp": {"size": 7275900, "sha1": "8FA56CB9988FC0B1D37FEF5EC83F2A565D6A9A5F"},
            "maps/island_c2.bsp": {"size": 7529843, "sha1": "E2FFCF391859A8DFAB6EF6461D2023FC57725E8C"},
            "maps/island_c3.bsp": {"size": 10286663, "sha1": "E152DCAA190544C55B99DB7BCB614BECF649796E"}
        }
    },
    "screenshots": [
        "reports/walk_run/round9_c2_a.png",
        "reports/walk_run/round9_i1_a.png",
        "reports/walk_run/round9_i2_a.png",
        "reports/walk_run/round9_i3_a.png",
        "reports/walk_run/round9_wheat_a.png",
        "reports/walk_run/round9b_c1b_a.png",
        "reports/walk_run/round9b_c3c_a.png"
    ],
    "discarded": [
        "reports/walk_run/round9_c1_a.png",
        "reports/walk_run/round9_tabletest_a.png",
        "reports/walk_run/round9_table002test_a.png",
        "reports/walk_run/round9b_c1_a.png",
        "reports/walk_run/round9b_c3_a.png",
        "reports/walk_run/round9b_c3b_a.png"
    ],
    "note": "7 个新增实体全部 prop_dynamic_override / solid=0；第九批 smoke 7/7 PASS，PVS/几何/nav/碰撞未动。"
}

P.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(P)
