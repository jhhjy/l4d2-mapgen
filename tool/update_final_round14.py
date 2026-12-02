# -*- coding: utf-8 -*-
"""把第十四批写进总 JSON：更新轮数/实体数/总量，并补 round14 明细。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
P = ROOT / "reports" / "all_maps_details_final_20261122.json"
data = json.loads(P.read_text(encoding="utf-8"))

data["generated_at"] = "2026-11-23T04:05:00+08:00"
data["rounds"] = 14
data["total_added_props"] = 90
data["total_bsp_size_final"] = 222289471
data["total_bsp_delta"] = 3849975
data["total_bsp_delta_percent"] = 1.7625

log = "reports/walk_run/smoke_round14_20261123.log"
if log not in data["smoke_logs"]:
    data["smoke_logs"].append(log)

for row in data["map_totals"]:
    if row["map"] == "skyscraper_c1":
        row["bsp_bytes"] = 28832427
    elif row["map"] == "skyscraper_c2":
        row["bsp_bytes"] = 33559293
    elif row["map"] == "skyscraper_c3":
        row["bsp_bytes"] = 35383665
    elif row["map"] == "metro_c1":
        row["bsp_bytes"] = 16184910

data["historical"]["round14"] = "城市撤离遗留物：c1 红行李堆、c2/c3 行李箱、m1 站台大行李堆"
data["historical"]["round14_json"] = "reports/all_maps_detail_round14_install_20261123.json"

data["regression"]["fps_note"] = (
    "FPS 回归只覆盖前四批 20 个实体；第五/第六/第七批共 36 个小件、第八批 9 个、"
    "第九批 7 个、第十批 3 个、第十一批 3 个、第十二批 4 个、第十三批 4 个、"
    "第十四批 4 个都没有重跑 FPS。"
)

data["round14"] = {
    "scope": "城市撤离遗留物：skyscraper_c1 / c2 / c3 + metro_c1 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "skyscraper_c1",
            "target": "c1_detail_luggage",
            "model": "models/props_unique/airport/luggage1.mdl",
            "origin": "-1990 -1780 595.5",
            "yaw": 38,
            "classname": "prop_dynamic_override",
            "note": "中心广场出租车/报刊箱旁，离出租车 150.0；实拍为红褐色行李堆",
        },
        {
            "map": "skyscraper_c2",
            "target": "c2_detail_luggage",
            "model": "models/props_unique/airport/luggage2.mdl",
            "origin": "1730 2380 358.5",
            "yaw": 55,
            "classname": "prop_dynamic_override",
            "note": "广场北侧施工桶旁，离桶 150.0；实拍为棕色行李箱平放",
        },
        {
            "map": "skyscraper_c3",
            "target": "c3_detail_luggage",
            "model": "models/props_unique/airport/luggage4.mdl",
            "origin": "1530 2140 381.5",
            "yaw": 115,
            "classname": "prop_dynamic_override",
            "note": "垃圾箱北侧，离垃圾箱 150.0；初版 yaw 25 窄面像木板，改 115 后宽面朝北侧机位",
        },
        {
            "map": "metro_c1",
            "target": "m1_detail_luggage_pile",
            "model": "models/props_unique/airport/luggage_pile1.mdl",
            "origin": "-1010 -1480 -663.0",
            "yaw": 35,
            "classname": "prop_dynamic_override",
            "note": "站台报刊堆旁，离报纸堆 150.0；实拍为大件行李堆，占地约 188×158×120",
        },
    ],
    "bsp_deltas": [
        {"map": "skyscraper_c1", "before": 28775803, "after": 28832427, "delta": 56624},
        {"map": "skyscraper_c2", "before": 33505999, "after": 33559293, "delta": 53294},
        {"map": "skyscraper_c3", "before": 35333426, "after": 35383665, "delta": 50239},
        {"map": "metro_c1", "before": 16105637, "after": 16184910, "delta": 79273},
    ],
    "bsp_delta_total": 239430,
    "bsp_delta_percent": 0.1078,
    "install_json": "reports/all_maps_detail_round14_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round14_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round14_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round14_20261123.json",
    "candidates_json": "reports/all_maps_detail_round14_candidates_20261123.json",
    "smoke_log": log,
    "smoke_passed": 4,
    "smoke_failed": 0,
    "contact": "reports/walk_run/round14_details_contact_20261123.jpg",
    "screenshots": [
        "reports/walk_run/round14_c1_a.png",
        "reports/walk_run/round14_c2b_a.png",
        "reports/walk_run/round14_c3f_a.png",
        "reports/walk_run/round14_m1_a.png",
    ],
    "discarded": [
        "reports/walk_run/round14_c2_a.png",
        "reports/walk_run/round14_c3_a.png",
        "reports/walk_run/round14_c3b_a.png",
        "reports/walk_run/round14_c3c_a.png",
        "reports/walk_run/round14_c3d_a.png",
        "reports/walk_run/round14_c3e_a.png",
    ],
    "island_vpk_unchanged": {
        "size": 51800523,
        "sha256": "22423C774C7A6195AF8D83DBC5ABDC1F708075BEFDFFE3008EE9933FB2449597",
        "note": "第十四批不动海岛，VPK 保持第十三批终态；工作区/addons/pack 三包同哈希",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0；第十四批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。c2 计划 z 初值 378.5 与实测地面 356.0 不符，改为 358.5；c3 初版窄面像木板，yaw 25→115 后重拍。",
}

P.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print("[WRITE]", P, "rounds", data["rounds"], "props", data["total_added_props"],
      "total", data["total_bsp_size_final"])
