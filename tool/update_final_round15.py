# -*- coding: utf-8 -*-
"""把第十五批写入 11 图总 JSON，更新轮次、总量、地图尺寸和摘要。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PATH = ROOT / "reports" / "all_maps_details_final_20261122.json"

d = json.loads(PATH.read_text(encoding="utf-8"))
d["generated_at"] = "2026-11-23T12:10:00+08:00"
d["rounds"] = 15
d["total_added_props"] = 94
d["total_bsp_size_final"] = 222410577
d["total_bsp_delta"] = 3971081
d["total_bsp_delta_percent"] = 1.8179
d["total_pvs_bytes"] = 32439014
d["all_pvs_same"] = True
d["all_smoke_pass"] = True
d["all_game_copies_same"] = True

# 地图尺寸更新：只改本轮 4 张图，PVS 不变
new_sizes = {
    "island_c1": 7421172,
    "island_c2": 7661049,
    "island_c3": 10397575,
    "wheat_c1": 15194740,
}
for row in d["map_totals"]:
    if row["map"] in new_sizes:
        row["bsp_bytes"] = new_sizes[row["map"]]

d["smoke_logs"].append("reports/walk_run/smoke_round15_20261123.log")

# 历史轮次摘要
d["historical"]["round15"] = "海岛营地睡眠区 + 麦田拖拉机：i1/i2 新睡袋、i3 第二只睡袋、wheat 拖拉机"
d["historical"]["round15_json"] = "reports/all_maps_detail_round15_install_20261123.json"

# 回归说明补上第十五批
if "regression" in d:
    d["regression"]["fps_note"] = (
        "FPS 回归只覆盖前四批 20 个实体；第五/第六/第七批共 36 个小件、第八批 9 个、"
        "第九批 7 个、第十批 3 个、第十一批 3 个、第十二批 4 个、第十三批 4 个、"
        "第十四批 4 个、第十五批 4 个都没有重跑 FPS。"
    )

d["round15"] = {
    "scope": "海岛营地睡眠区 + 麦田拖拉机：i1/i2 新睡袋、i3 第二只睡袋、wheat 拖拉机",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "island_c1",
            "target": "i1_detail_sleeping_bag",
            "model": "models/props_equipment/sleeping_bag1.mdl",
            "origin": "1230 50 706.4",
            "yaw": 50,
            "classname": "prop_dynamic_override",
            "note": "营火西南侧，离营火 150.0；绿色双人睡袋，实拍为绿+格纹铺开",
        },
        {
            "map": "island_c2",
            "target": "i2_detail_sleeping_bag",
            "model": "models/props_equipment/sleeping_bag2.mdl",
            "origin": "-1600 -2050 1215.9",
            "yaw": 30,
            "classname": "prop_dynamic_override",
            "note": "营地南侧，离垃圾堆 149.8；蓝色睡袋，贴台阶上沿",
        },
        {
            "map": "island_c3",
            "target": "i3_detail_sleeping_bag2",
            "model": "models/props_equipment/sleeping_bag2.mdl",
            "origin": "2290 1650 848.0",
            "yaw": 115,
            "classname": "prop_dynamic_override",
            "note": "营地东侧，离塑料椅 150.0；与原有绿睡袋配成两只",
        },
        {
            "map": "wheat_c1",
            "target": "wheat_detail_tractor",
            "model": "models/props_vehicles/tractor.mdl",
            "origin": "1700 2660 521.5",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "红谷仓/白谷仓之间、草垛南侧，离睡袋 150.0；hull 约 236×86×100",
        },
    ],
    "bsp_deltas": [
        {"map": "island_c1", "before": 7391475, "after": 7421172, "delta": 29697},
        {"map": "island_c2", "before": 7634163, "after": 7661049, "delta": 26886},
        {"map": "island_c3", "before": 10369364, "after": 10397575, "delta": 28211},
        {"map": "wheat_c1", "before": 15158428, "after": 15194740, "delta": 36312},
    ],
    "bsp_delta_total": 121106,
    "bsp_delta_percent": 0.0545,
    "install_json": "reports/all_maps_detail_round15_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round15_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round15_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round15_20261123.json",
    "candidates_json": "reports/all_maps_detail_round15_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round15_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "contact": "reports/walk_run/round15_details_contact_20261123.jpg",
    "screenshots": [
        "reports/walk_run/round15_i1c_a.png",
        "reports/walk_run/round15_i2_a.png",
        "reports/walk_run/round15_i3_a.png",
        "reports/walk_run/round15_wheat_a.png",
    ],
    "discarded": [
        "reports/walk_run/round15_i1_a.png",
        "reports/walk_run/round15_i1b_a.png",
    ],
    "island_vpk": {
        "previous_size": 51800523,
        "previous_sha256": "22423C774C7A6195AF8D83DBC5ABDC1F708075BEFDFFE3008EE9933FB2449597",
        "size": 51885317,
        "sha256": "5A005275B8D68C37421F3898FD7422A7F65F7E17B1BFFB10342025E28E2417FB",
        "note": "海岛图从 island_campaign.vpk 加载，必须先重打 VPK 再实拍；工作区/addons/pack 三包同哈希，包内三张 BSP 与工作区一致",
    },
    "note": (
        "4 个新增实体全部 prop_dynamic_override / solid=0；第十五批 smoke 4/4 PASS，"
        "PVS/几何/nav/碰撞未动。i1 首次拍摄因海岛 VPK 仍是旧包而空画面，重打后正常；"
        "wheat 拖拉机为绿色农用车，轮胎落地、比例正常。"
    ),
}

PATH.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"[WRITE] {PATH} rounds={d['rounds']} props={d['total_added_props']} total={d['total_bsp_size_final']}")
