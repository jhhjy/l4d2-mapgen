# -*- coding: utf-8 -*-
"""把第十三批终态合并进 11 图总 JSON。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
path = ROOT / "reports" / "all_maps_details_final_20261122.json"
data = json.loads(path.read_text(encoding="utf-8"))

data["generated_at"] = "2026-11-23T03:02:00+08:00"
data["rounds"] = 13
data["total_added_props"] = 86
data["total_bsp_size_final"] = 222050041
data["total_bsp_delta"] = 3610545
data["total_bsp_delta_percent"] = 1.6529
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True
if "reports/walk_run/smoke_round13_20261123.log" not in data["smoke_logs"]:
    data["smoke_logs"].append("reports/walk_run/smoke_round13_20261123.log")
data["regression"]["fps_note"] = (
    "FPS 回归只覆盖前四批 20 个实体；第五/第六/第七批共 36 个小件、"
    "第八批 9 个、第九批 7 个、第十批 3 个、第十一批 3 个、第十二批 4 个、"
    "第十三批 4 个都没有重跑 FPS。"
)
data["historical"]["round13"] = "海岛/农场露营生活件：i1 营火盆、i2 第三把塑料椅、i3/wheat 睡袋"
data["historical"]["round13_json"] = "reports/all_maps_detail_round13_install_20261123.json"

for row in data["map_totals"]:
    if row["map"] == "island_c1":
        row["bsp_bytes"] = 7391475
    elif row["map"] == "island_c2":
        row["bsp_bytes"] = 7634163
    elif row["map"] == "island_c3":
        row["bsp_bytes"] = 10369364
    elif row["map"] == "wheat_c1":
        row["bsp_bytes"] = 15158428

data["round13"] = {
    "scope": "海岛/农场露营生活件：island_c1 / island_c2 / island_c3 / wheat_c1 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "island_c1",
            "target": "i1_detail_firepit",
            "model": "models/props_unique/firepit_campground.mdl",
            "origin": "1320 170 707.89",
            "yaw": 20,
            "classname": "prop_dynamic_override",
            "note": "营地西侧草地，地面 706.44，离烤架 143.2；实拍是石圈营火盆，无火焰",
        },
        {
            "map": "island_c2",
            "target": "i2_detail_chair3",
            "model": "models/props_urban/plastic_chair001.mdl",
            "origin": "-1420 -1850 1204.532",
            "yaw": 140,
            "classname": "prop_dynamic_override",
            "note": "野餐桌东侧，地面 1202.294，离桌心 120.4；把两椅一桌补成三人座",
        },
        {
            "map": "island_c3",
            "target": "i3_detail_sleepbag",
            "model": "models/props_equipment/sleeping_bag1.mdl",
            "origin": "2080 1580 844.73",
            "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "火桶与第二把椅子之间，地面 843.215，离椅子 92.2；平铺睡袋补过夜痕迹",
        },
        {
            "map": "wheat_c1",
            "target": "wheat_detail_sleepbag",
            "model": "models/props_equipment/sleeping_bag2.mdl",
            "origin": "1610 2780 520.52",
            "yaw": 60,
            "classname": "prop_dynamic_override",
            "note": "草垛旁草地，地面 519.0，离 haybails_single 150.0；农场工人睡袋",
        },
    ],
    "bsp_deltas": [
        {"map": "island_c1", "before": 7362099, "after": 7391475, "delta": 29376},
        {"map": "island_c2", "before": 7607602, "after": 7634163, "delta": 26561},
        {"map": "island_c3", "before": 10341476, "after": 10369364, "delta": 27888},
        {"map": "wheat_c1", "before": 15122426, "after": 15158428, "delta": 36002},
    ],
    "install_json": "reports/all_maps_detail_round13_install_20261123.json",
    "install_c2_json": "reports/all_maps_detail_round13_install_c2_20261123.json",
    "verify_json": "reports/all_maps_detail_round13_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round13_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round13_20261123.json",
    "candidates_json": "reports/all_maps_detail_round13_candidates_20261123.json",
    "i2_chair_candidates_json": "reports/all_maps_detail_round13_i2chair_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round13_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "contact": "reports/walk_run/round13_details_contact_20261123.jpg",
    "island_vpk": {
        "size": 51800523,
        "sha256": "22423C774C7A6195AF8D83DBC5ABDC1F708075BEFDFFE3008EE9933FB2449597",
        "addon_same": True,
        "pack_same": True,
        "inner": {
            "maps/island_c1.bsp": {
                "size": 7391475,
                "sha1": "995B9A5C2632EA530EEE1378EA4C456D1D44904B",
            },
            "maps/island_c2.bsp": {
                "size": 7634163,
                "sha1": "D3015A898E97A82A349A8C48C7024CE3057C3E97",
            },
            "maps/island_c3.bsp": {
                "size": 10369364,
                "sha1": "C113D85C91E877E7480029E7B8B1B2B76A45AB35",
            },
        },
        "note": "wheat_c1 不进海岛 VPK，只更新游戏 left4dead2/maps",
    },
    "screenshots": [
        "reports/walk_run/round13_clean_i1_a.png",
        "reports/walk_run/round13_clean_i2_a.png",
        "reports/walk_run/round13_clean_i3_a.png",
        "reports/walk_run/round13_clean_wheat_a.png",
    ],
    "discarded": [
        "reports/walk_run/round13_i1_a.png",
        "reports/walk_run/round13_i1b_a.png",
        "reports/walk_run/round13_i1c_a.png",
        "reports/walk_run/round13_i2_a.png",
        "reports/walk_run/round13_i2b_a.png",
        "reports/walk_run/round13_i2b_b.png",
        "reports/walk_run/round13_i2c_a.png",
        "reports/walk_run/round13_i2c_b.png",
        "reports/walk_run/round13_i2d_a.png",
        "reports/walk_run/round13_i2d_b.png",
        "reports/walk_run/round13_i2e_a.png",
        "reports/walk_run/round13_i2e_b.png",
        "reports/walk_run/round13_i2f_b.png",
        "reports/walk_run/round13_i2g_a.png",
        "reports/walk_run/round13_i2g_b.png",
        "reports/walk_run/round13_i3_a.png",
        "reports/walk_run/round13_wheat_a.png",
    ],
    "note": (
        "4 个新增实体全部 prop_dynamic_override / solid=0；第十三批 smoke 4/4 PASS，"
        "PVS/几何/nav/碰撞未动。i2 先试 cooler.mdl（实拍是自动售货机）、"
        "plastic_water_jug001（实拍是敞口蓝盆）、fairground_tent_closed（134×137 占地，"
        "营地内四角和边中点越界，无落点），最终改第三把塑料椅。验收图统一隐藏武器视图后重拍。"
    ),
}

path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("[WRITE]", path)
print("rounds", data["rounds"], "props", data["total_added_props"], "bsp", data["total_bsp_size_final"])
print("delta", data["total_bsp_delta"], data["total_bsp_delta_percent"])
print("round13", data["round13"]["new_entity_count"], data["round13"]["island_vpk"]["size"])
