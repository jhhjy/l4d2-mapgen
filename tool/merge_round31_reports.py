# -*- coding: utf-8 -*-
"""把第三十一批合并进总表 JSON，并保留第三十批口径备份。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TOTAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round31_verify_20261123.json"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round31_20261123.json"

# 合并前先留一份 round30 口径，便于回滚校对。
backup = TOTAL.with_suffix(".json.before-round31")
if not backup.exists():
    shutil.copy2(TOTAL, backup)

total = json.loads(TOTAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

# 顶层总量、轮次、实体数与 smoke 日志全部推进到第三十一批。
total["generated_at"] = "2026-11-23T19:10:00+08:00"
total["rounds"] = 31
total["total_added_props"] = 158
total["total_bsp_size_final"] = 226466276
total["total_bsp_delta"] = 8026780
total["total_bsp_delta_percent"] = 3.6746
total["total_pvs_bytes"] = 32439014
total["all_pvs_same"] = True
total["all_smoke_pass"] = True
total["all_game_copies_same"] = True
total["map_totals"] = verify["map_totals"]
total["smoke_logs"] = total["smoke_logs"] + ["reports/walk_run/smoke_round31_20261123.log"]

# detail 计数复核：156 个 detail + 第一轮两台旧车 = 158。
total["count_audit"] = {
    "detail_targets_in_vmf": 156,
    "non_detail_added_entities": 2,
    "non_detail_targets": ["c2_abandoned_taxi", "c3_abandoned_hatch"],
    "total_added_props": 158,
    "note": "156 个 detail targetname + c2 出租车、c3 掀背车 = 158；两台车为第一轮加入，命名不含 detail",
}

total["round31"] = {
    "scope": "站台保洁 + 海岛营地炊事与对坐：metro_c2 / metro_c3 / island_c3 / island_c1 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "metro_c2",
            "target": "m2_detail_mopbucket2",
            "model": "models/props_unique/mopbucket01.mdl",
            "origin": "-3110 320 -669.5",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "行李堆西南侧约123.5、售货机西北侧补黄色拖把桶；桶在行李堆前，从西侧可完整看到",
        },
        {
            "map": "metro_c3",
            "target": "m3_detail_trashcan2",
            "model": "models/props_interiors/trashcan01.mdl",
            "origin": "-3150 420 -669.9",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "拖把桶北侧约130、向西错开50补室内垃圾桶，和拖把桶组成站台西端保洁角",
        },
        {
            "map": "island_c3",
            "target": "i3_detail_grill",
            "model": "models/props_interiors/bbq_grill.mdl",
            "origin": "2080 1440 859.1",
            "yaw": 141,
            "classname": "prop_dynamic_override",
            "note": "野餐桌东北约143、睡袋北侧约140补烧烤炉，炉口朝野餐桌，给码头营地一个炊事角",
        },
        {
            "map": "island_c1",
            "target": "i1_detail_campchair2",
            "model": "models/props_urban/plastic_chair001.mdl",
            "origin": "1240 260 689.8",
            "yaw": 312,
            "classname": "prop_dynamic_override",
            "note": "篝火西南约120补第二把白椅并朝向火堆，和现有营地椅围成对坐",
        },
    ],
    "bsp_deltas": [
        {"map": "metro_c2", "before": 23900422, "after": 23992066, "delta": 91644, "ent_before": 91318, "ent_after": 91634},
        {"map": "metro_c3", "before": 22786742, "after": 22866227, "delta": 79485, "ent_before": 79158, "ent_after": 79475},
        {"map": "island_c3", "before": 10426102, "after": 10454943, "delta": 28841, "ent_before": 28518, "ent_after": 28831},
        {"map": "island_c1", "before": 7481521, "after": 7512177, "delta": 30656, "ent_before": 30321, "ent_after": 30641},
    ],
    "total_bsp_delta_round31": 230626,
    "total_bsp_after_round31": 226466276,
    "total_bsp_delta_percent": 0.1019,
    "cumulative_delta_bytes": 8026780,
    "cumulative_delta_percent": 3.6746,
    "install_json": "reports/all_maps_detail_round31_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round31_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round31_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round31_20261123.json",
    "candidates_json": "reports/all_maps_detail_round31_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round31_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round31_m2_mopbucket_final_a.png",
        "reports/walk_run/round31_m2_mopbucket_final_b.png",
        "reports/walk_run/round31_m3_trashcan_final_a.png",
        "reports/walk_run/round31_m3_trashcan_final_b.png",
        "reports/walk_run/round31_i3_grill_final_a.png",
        "reports/walk_run/round31_i3_grill_final_b.png",
        "reports/walk_run/round31_i1_campchair_final_a.png",
        "reports/walk_run/round31_i1_campchair_final_b.png",
        "reports/walk_run/round31_contact_sheet.png",
    ],
    "discarded": [
        "reports/walk_run/round31_m2_mopbucket_a.png",
        "reports/walk_run/round31_m2_mopbucket_b.png",
        "reports/walk_run/round31_m2_mopbucket2_a.png",
        "reports/walk_run/round31_m2_mopbucket2_b.png",
        "reports/walk_run/round31_m3_trashcan2_a.png",
        "reports/walk_run/round31_m3_trashcan2_b.png",
        "reports/walk_run/round31_m3_trashcan3_a.png",
        "reports/walk_run/round31_i3_grill_a.png",
        "reports/walk_run/round31_i3_grill_b.png",
        "reports/walk_run/round31_i3_grill2_b.png",
        "reports/walk_run/round31_i3_grill3_b.png",
    ],
    "vpk": {
        "bytes": 52088410,
        "sha256": "9C5DCA7A3318A0C4592B1FDE877B67120E26EE7F53BD9FFC4B960496D4D62D73",
        "note": "第三十一批海岛 i3 烧烤炉 + i1 第二把白椅，island_campaign.vpk 由 52,028,913 增至 52,088,410，增量 +59,497 恰好等于 i3 +28,841 与 i1 +30,656 之和；工作区/addons/pack 三包同哈希，VPK 内三张 BSP 与工作区逐字节一致",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；四图 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。m2 初版 -2950 530 被行李堆挡、东南侧机位又撞墙，最终改到行李堆西南 -3110 320；m3 初版与拖把桶同列重叠，向西错开 50 到 -3150 420；i3 初版细节有队友手臂入画，改从北侧拍；i1 两机位一次通过。调试 move 脚本会留下旧 ENT 副本，m2/m3 已回滚安装前并按终版坐标重装。",
    "status": "4/4 smoke PASS；14 flags 全 true",
}

TOTAL.write_text(json.dumps(total, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# plan 的相机字段按最终实拍机位回写；保留候选说明。
plan = json.loads(PLAN.read_text(encoding="utf-8"))
plan["maps"]["metro_c2"]["camera"] = {"pos": "-3300 200 -610", "pitch": 18, "yaw": 32}
plan["maps"]["metro_c2"]["camera2"] = {"pos": "-3230 250 -620", "pitch": 13, "yaw": 33}
plan["maps"]["metro_c3"]["camera"] = {"pos": "-3000 220 -610", "pitch": 15, "yaw": 108}
plan["maps"]["metro_c3"]["camera2"] = {"pos": "-3100 160 -620", "pitch": 13, "yaw": 90}
plan["maps"]["island_c3"]["camera"] = {"pos": "2200 1800 950", "pitch": 18, "yaw": 245}
plan["maps"]["island_c3"]["camera2"] = {"pos": "2180 1330 920", "pitch": 12, "yaw": 132}
plan["maps"]["island_c1"]["camera"] = {"pos": "1450 350 800", "pitch": 18, "yaw": 230}
plan["maps"]["island_c1"]["camera2"] = {"pos": "1380 400 780", "pitch": 16, "yaw": 225}
PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print("TOTAL", total["rounds"], total["total_added_props"], total["total_bsp_size_final"], total["total_bsp_delta_percent"])
print("PLAN cameras updated")
