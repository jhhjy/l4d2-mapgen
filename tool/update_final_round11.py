# -*- coding: utf-8 -*-
"""把第十一批终态合并进 11 图总 JSON。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
path = ROOT / "reports" / "all_maps_details_final_20261122.json"
data = json.loads(path.read_text(encoding="utf-8"))

data["generated_at"] = "2026-11-23T01:45:00+08:00"
data["rounds"] = 11
data["total_added_props"] = 78
data["total_bsp_size_final"] = 221811674
data["total_bsp_delta"] = 3372178
data["total_bsp_delta_percent"] = 1.5437
data["smoke_logs"].append("reports/walk_run/smoke_round11b_20261123.log")
data["regression"]["fps_note"] = (
    "FPS 回归只覆盖前四批 20 个实体；第五/第六/第七批共 36 个小件、"
    "第八批 9 个、第九批 7 个、第十批 3 个、第十一批 3 个都没有重跑 FPS。"
)
data["historical"]["round11"] = "海岛三关营地补齐：i1 冰桶、i2/i3 第二张野餐桌；i1 火桶无火焰已弃用"
data["historical"]["round11_json"] = "reports/all_maps_detail_round11_install_20261123.json"

for row in data["map_totals"]:
    if row["map"] == "island_c1":
        row["bsp_bytes"] = 7333046
    elif row["map"] == "island_c2":
        row["bsp_bytes"] = 7581362
    elif row["map"] == "island_c3":
        row["bsp_bytes"] = 10313909

data["round11"] = {
    "scope": "海岛三关营地补齐：island_c1 / island_c2 / island_c3 各补 1 件；只改 ENTITIES",
    "new_entity_count": 3,
    "new_entities": [
        {
            "map": "island_c1",
            "target": "i1_detail_icechest",
            "model": "models/props_urban/plastic_icechest001.mdl",
            "origin": "1350 340 675.850",
            "yaw": 30,
            "classname": "prop_dynamic_override",
            "note": "营地烤架/野餐桌旁，离最近道具 148.7；原 barrel_fire 实拍只有铁桶、无火焰，已弃用",
        },
        {
            "map": "island_c2",
            "target": "i2_detail_picnic2",
            "model": "models/props_interiors/table_picnic.mdl",
            "origin": "-1510 -1770 1203.401",
            "yaw": 20,
            "classname": "prop_dynamic_override",
            "note": "离原塑料椅 150；第二张野餐桌，和火桶/冰桶组成营地用餐区",
        },
        {
            "map": "island_c3",
            "target": "i3_detail_picnic",
            "model": "models/props_interiors/table_picnic.mdl",
            "origin": "1970 1530 839.014",
            "yaw": 20,
            "classname": "prop_dynamic_override",
            "note": "离原塑料椅 150.3；夜间营地平台下方草地，灯柱在左侧、不挡桌体",
        },
    ],
    "failed_model": {
        "model": "models/props_junk/barrel_fire.mdl",
        "maps": ["island_c1"],
        "result": "实拍只显示普通铁桶，没有火焰/火光，和油桶难以区分；已回退 pre-round11 改用 plastic_icechest001",
        "bad_backup": "maps/_all_details_round11_backup_20261123/island_c1.bsp.round11_fire.bsp",
    },
    "bsp_deltas": [
        {"map": "island_c1", "before": 7304309, "after": 7333046, "delta": 28737},
        {"map": "island_c2", "before": 7555442, "after": 7581362, "delta": 25920},
        {"map": "island_c3", "before": 10286663, "after": 10313909, "delta": 27246},
    ],
    "install_json": "reports/all_maps_detail_round11_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round11_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round11_points_20261123.json",
    "candidates_json": "reports/all_maps_detail_round11_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round11b_20261123.log",
    "smoke_passed": 3,
    "smoke_failed": 0,
    "contact": "reports/walk_run/round11_details_contact_20261123.jpg",
    "island_vpk": {
        "size": 51633838,
        "sha256": "C617F4516B4C54B8BFC7059CCE771A71AFAF729272A5622D6945023D077EAE86",
        "addon_same": True,
        "pack_same": True,
        "inner": {
            "maps/island_c1.bsp": {
                "size": 7333046,
                "sha1": "47B40ED89C013851892C5D9323C01BB45E185FB4",
            },
            "maps/island_c2.bsp": {
                "size": 7581362,
                "sha1": "0ABC4D4C3DC0FFDAD1C63BC0A98D3EE7F4E4DD07",
            },
            "maps/island_c3.bsp": {
                "size": 10313909,
                "sha1": "E29FA2F660ADE09C36EACDCC1438E3D7366A38F2",
            },
        },
    },
    "screenshots": [
        "reports/walk_run/round11_i1b_a.png",
        "reports/walk_run/round11_i2c_a.png",
        "reports/walk_run/round11_i3b_a.png",
    ],
    "discarded": [
        "reports/walk_run/round11_i1_a.png",
        "reports/walk_run/round11_i2_a.png",
        "reports/walk_run/round11_i2b_a.png",
        "reports/walk_run/round11_i3_a.png",
        "reports/walk_run/round11_i3c_a.png",
    ],
    "note": "3 个新增实体全部 prop_dynamic_override / solid=0；第十一批 smoke 3/3 PASS，PVS/几何/nav/碰撞未动。i1 火桶无火焰已弃用，最终为冰桶。",
}

path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("[WRITE]", path)
print("rounds", data["rounds"], "props", data["total_added_props"], "bsp", data["total_bsp_size_final"])
print("delta", data["total_bsp_delta"], data["total_bsp_delta_percent"])
print("round11", data["round11"]["new_entity_count"], data["round11"]["island_vpk"]["size"])
