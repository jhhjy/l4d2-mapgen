# -*- coding: utf-8 -*-
"""把第十二批终态合并进 11 图总 JSON。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
path = ROOT / "reports" / "all_maps_details_final_20261122.json"
data = json.loads(path.read_text(encoding="utf-8"))

data["generated_at"] = "2026-11-23T02:15:00+08:00"
data["rounds"] = 12
data["total_added_props"] = 82
data["total_bsp_size_final"] = 221930214
data["total_bsp_delta"] = 3490718
data["total_bsp_delta_percent"] = 1.598
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True
data["smoke_logs"].append("reports/walk_run/smoke_round12_20261123.log")
data["regression"]["fps_note"] = (
    "FPS 回归只覆盖前四批 20 个实体；第五/第六/第七批共 36 个小件、"
    "第八批 9 个、第九批 7 个、第十批 3 个、第十一批 3 个、第十二批 4 个都没有重跑 FPS。"
)
data["historical"]["round12"] = "营地/农场座椅与垃圾桶：i1 金属垃圾桶、i2/i3 第二把塑料椅、wheat 午餐桌旁椅子"
data["historical"]["round12_json"] = "reports/all_maps_detail_round12_install_20261123.json"

for row in data["map_totals"]:
    if row["map"] == "island_c1":
        row["bsp_bytes"] = 7362099
    elif row["map"] == "island_c2":
        row["bsp_bytes"] = 7607602
    elif row["map"] == "island_c3":
        row["bsp_bytes"] = 10341476
    elif row["map"] == "wheat_c1":
        row["bsp_bytes"] = 15122426

data["round12"] = {
    "scope": "营地/农场座椅与垃圾桶：island_c1 / island_c2 / island_c3 / wheat_c1 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "island_c1",
            "target": "i1_detail_garbagecan",
            "model": "models/props_urban/garbage_can002.mdl",
            "origin": "1480 40 709.667",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "营地北侧、野餐桌与烤架旁；地面 708.167，离最近道具 table_picnic 134.5",
        },
        {
            "map": "island_c2",
            "target": "i2_detail_chair2",
            "model": "models/props_urban/plastic_chair001.mdl",
            "origin": "-1660 -1710 1206.303",
            "yaw": 260,
            "classname": "prop_dynamic_override",
            "note": "第二把塑料椅；地面 1204.065，离冰桶 150.0，与原椅、火桶围成营地组",
        },
        {
            "map": "island_c3",
            "target": "i3_detail_chair2",
            "model": "models/props_urban/plastic_chair001.mdl",
            "origin": "2170 1560 851.255",
            "yaw": 120,
            "classname": "prop_dynamic_override",
            "note": "夜间营地第二把塑料椅；地面 849.018，离火桶 150.0，避开垃圾堆/木箱",
        },
        {
            "map": "wheat_c1",
            "target": "wheat_detail_chair",
            "model": "models/props_urban/plastic_chair001.mdl",
            "origin": "2460 1280 521.238",
            "yaw": 320,
            "classname": "prop_dynamic_override",
            "note": "午餐桌西侧；地面 519.0，离 table_picnic 150.0，烤架约 213",
        },
    ],
    "bsp_deltas": [
        {"map": "island_c1", "before": 7333046, "after": 7362099, "delta": 29053},
        {"map": "island_c2", "before": 7581362, "after": 7607602, "delta": 26240},
        {"map": "island_c3", "before": 10313909, "after": 10341476, "delta": 27567},
        {"map": "wheat_c1", "before": 15086746, "after": 15122426, "delta": 35680},
    ],
    "install_json": "reports/all_maps_detail_round12_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round12_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round12_points_20261123.json",
    "candidates_json": "reports/all_maps_detail_round12_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round12_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "contact": "reports/walk_run/round12_details_contact_20261123.jpg",
    "island_vpk": {
        "size": 51716698,
        "sha256": "E6B277F59C1A65D2315B5CB443D567CF3276E05143618386031B199C7A39986E",
        "addon_same": True,
        "pack_same": True,
        "inner": {
            "maps/island_c1.bsp": {
                "size": 7362099,
                "sha1": "A2577EC9748197817C7AA924B99B97FF74BFD269",
            },
            "maps/island_c2.bsp": {
                "size": 7607602,
                "sha1": "75E74F8AB32054D73C6495125BEB55856C7B2463",
            },
            "maps/island_c3.bsp": {
                "size": 10341476,
                "sha1": "54B9C54E58443099A4A37AC0124406C0ACC2CB7A",
            },
        },
        "note": "wheat_c1 不进海岛 VPK，只更新游戏 left4dead2/maps",
    },
    "screenshots": [
        "reports/walk_run/round12_i1c_a.png",
        "reports/walk_run/round12_i2d_a.png",
        "reports/walk_run/round12_i3d_a.png",
        "reports/walk_run/round12_wheatc_a.png",
    ],
    "discarded": [
        "reports/walk_run/round12_i1_a.png",
        "reports/walk_run/round12_i1b_a.png",
        "reports/walk_run/round12_i2_a.png",
        "reports/walk_run/round12_i2b_a.png",
        "reports/walk_run/round12_i2c_a.png",
        "reports/walk_run/round12_i3_a.png",
        "reports/walk_run/round12_i3b_a.png",
        "reports/walk_run/round12_i3c_a.png",
        "reports/walk_run/round12_wheat_a.png",
        "reports/walk_run/round12_wheatb_a.png",
    ],
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0；第十二批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。i1 首拍机位朝东只拍山坡、i3 首拍新椅被枪挡住，均已重拍；最终图见 screenshots。",
}

path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("[WRITE]", path)
print("rounds", data["rounds"], "props", data["total_added_props"], "bsp", data["total_bsp_size_final"])
print("delta", data["total_bsp_delta"], data["total_bsp_delta_percent"])
print("round12", data["round12"]["new_entity_count"], data["round12"]["island_vpk"]["size"])
