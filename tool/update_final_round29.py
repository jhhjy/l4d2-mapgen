# -*- coding: utf-8 -*-
"""把第二十九批终态合并进 11 图总 JSON：总量、map_totals、计数审计与 round29 明细。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round29_verify_20261123.json"

final = json.loads(FINAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

# 顶层总量与校验状态
final["generated_at"] = "2026-11-23T17:45:00+08:00"
final["rounds"] = 29
final["total_added_props"] = 150
final["total_bsp_size_final"] = verify["total_bsp_bytes"]
final["total_bsp_delta"] = verify["cumulative_delta_bytes"]
final["total_bsp_delta_percent"] = verify["cumulative_delta_percent"]
final["total_pvs_bytes"] = verify["total_pvs_bytes"]
final["all_pvs_same"] = verify["flags"]["all_pvs_same"]
final["all_smoke_pass"] = verify["flags"]["smoke_4_of_4"]
final["all_game_copies_same"] = verify["flags"]["all_game_copies_same"]
final["map_totals"] = verify["map_totals"]

# 追加 smoke 日志
smoke_rel = "reports/walk_run/smoke_round29_20261123.log"
if smoke_rel not in final["smoke_logs"]:
    final["smoke_logs"].append(smoke_rel)

# 同步计数审计
final["count_audit"]["detail_targets_in_vmf"] = 148
final["count_audit"]["total_added_props"] = 150
final["count_audit"]["note"] = "148 个 detail targetname + c2 出租车、c3 掀背车 = 150；两台车为第一轮加入，命名不含 detail"

final["round29"] = {
    "scope": "站台行李堆 + 拖把桶 + 广场第二张长椅 + 海岛篝火白椅：metro_c2 / metro_c3 / skyscraper_c2 / island_c1 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "metro_c2",
            "target": "m2_detail_luggagepile",
            "model": "models/props_unique/airport/luggage_pile1.mdl",
            "origin": "-3175 425 -669",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "站台售货机西侧约176，遗落行李堆靠柱堆放，和报刊架、长椅同框，避免孤立在站台尽头"
        },
        {
            "map": "metro_c3",
            "target": "m3_detail_mopbucket",
            "model": "models/props_unique/mopbucket01.mdl",
            "origin": "-3100 300 -664",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "杯子堆西侧约162，黄色拖把桶停在站台地面，作为保洁维护痕迹；正南环境机位可同框站台边和长椅"
        },
        {
            "map": "skyscraper_c2",
            "target": "c2_detail_bench2",
            "model": "models/props_urban/bench002.mdl",
            "origin": "1870 2520 358",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "第二十六批长椅东侧约150，留约45单位空隙并排第二张绿长椅，形成候车座位排"
        },
        {
            "map": "island_c1",
            "target": "i1_detail_campchair",
            "model": "models/props_urban/plastic_chair001.mdl",
            "origin": "1400 100 709",
            "yaw": 139,
            "classname": "prop_dynamic_override",
            "note": "篝火东南约109，白椅面向火堆，和睡袋、野餐桌、垃圾桶同框，补齐营地座位"
        }
    ],
    "bsp_deltas": [
        {"map": "metro_c2", "before": 23809089, "after": 23900422, "delta": 91333, "ent_before": 90993, "ent_after": 91318},
        {"map": "metro_c3", "before": 22707581, "after": 22786742, "delta": 79161, "ent_before": 78845, "ent_after": 79158},
        {"map": "skyscraper_c2", "before": 33830553, "after": 33885738, "delta": 55185, "ent_before": 54873, "ent_after": 55178},
        {"map": "island_c1", "before": 7451188, "after": 7481521, "delta": 30333, "ent_before": 30004, "ent_after": 30321}
    ],
    "total_bsp_delta_round29": 256012,
    "total_bsp_after_round29": 226014984,
    "total_bsp_delta_percent": 0.1134,
    "cumulative_delta_bytes": 7575488,
    "cumulative_delta_percent": 3.468,
    "install_json": "reports/all_maps_detail_round29_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round29_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round29_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round29_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round29_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round29_c2_bench_a.png",
        "reports/walk_run/round29_c2_bench_b.png",
        "reports/walk_run/round29_m2_luggage_c_a.png",
        "reports/walk_run/round29_m2_luggage_detail.png",
        "reports/walk_run/round29_m3_mopbucket_cross_a.png",
        "reports/walk_run/round29_m3_mopbucket_detail_crop.png",
        "reports/walk_run/round29_i1_campchair_a.png",
        "reports/walk_run/round29_i1_campchair_b.png",
        "reports/walk_run/round29_contact_sheet.png"
    ],
    "discarded": [
        "reports/walk_run/round29_m2_luggage_a.png",
        "reports/walk_run/round29_m2_luggage_b.png",
        "reports/walk_run/round29_m3_mopbucket_a.png",
        "reports/walk_run/round29_m3_mopbucket_b.png",
        "reports/walk_run/round29_m3_mopbucket_low_a.png",
        "reports/walk_run/round29_m3_mopbucket_low_b.png",
        "reports/walk_run/round29_m3_mopbucket_east_a.png",
        "reports/walk_run/round29_m3_mopbucket_east_b.png",
        "reports/walk_run/round29_m3_mopbucket_east2_a.png",
        "reports/walk_run/round29_m3_mopbucket_east2_b.png",
        "reports/walk_run/round29_m3_mopbucket_cross_b.png",
        "reports/walk_run/round29_m3_mopbucket_detail_a.png",
        "reports/walk_run/round29_m3_mopbucket_detail2_b.png",
        "reports/walk_run/round29_m3_mopbucket_south_a.png"
    ],
    "vpk": {
        "bytes": 52001393,
        "sha256": "DF733E3F2BD47A25EF163A0DDD3AE3156D47C7904D6948D5921B803F413E96A7",
        "note": "第二十九批海岛 c1 改图，island_campaign.vpk 由 51,971,060 增至 52,001,393，增量恰好等于 c1 BSP +30,333；工作区/addons/pack 三包同哈希，VPK 内三张 BSP 与工作区逐字节一致"
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；第二十九批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。m2 初版在站台尽头距最近道具319，回滚后改到售货机西侧176；m3 立柱/钢索多次挡镜头，最终正南横看环境图+南侧近景裁切。海岛 c1 同步了游戏 maps 内的旧 loose 副本，避免旧图优先于 VPK。",
    "status": "4/4 smoke PASS；14 flags 全 true"
}

FINAL.write_text(json.dumps(final, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(FINAL)
print(final["rounds"], final["total_added_props"], final["total_bsp_size_final"], final["total_bsp_delta"], final["total_bsp_delta_percent"])
