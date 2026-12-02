# -*- coding: utf-8 -*-
"""把第十六批结果合并进总 JSON：16 轮、98 件、11 图 BSP 终态、round16 明细。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round16_verify_20261123.json"

data = json.loads(FINAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

data["generated_at"] = "2026-11-23T13:10:00+08:00"
data["rounds"] = 16
data["total_added_props"] = 98
data["total_bsp_size_final"] = verify["total_bsp_bytes"]
data["total_bsp_delta"] = verify["total_bsp_bytes"] - data["total_bsp_size_pre_optimization"]
data["total_bsp_delta_percent"] = round(
    data["total_bsp_delta"] / data["total_bsp_size_pre_optimization"] * 100, 4
)
data["total_pvs_bytes"] = verify["total_pvs_bytes"]
data["all_pvs_same"] = verify["flags"]["all_pvs_same"]
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True

smoke_log = "reports/walk_run/smoke_round16_20261123.log"
if smoke_log not in data["smoke_logs"]:
    data["smoke_logs"].append(smoke_log)

total_by_map = {row["map"]: row["bsp_bytes"] for row in verify["map_totals"]}
for row in data["map_totals"]:
    row["bsp_bytes"] = total_by_map[row["map"]]

data["round16"] = {
    "scope": "城市广场服务件 + 麦田农场补给区：c1 电话亭、c2 报刊箱、wheat 草垛/油泵",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "skyscraper_c1",
            "target": "c1_detail_phone_booth",
            "model": "models/props_equipment/phone_booth.mdl",
            "origin": "-2030 -2240 597.623",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场南侧、垃圾堆外缘，离垃圾堆 150.0；柱式公共电话亭，实拍偏窄但蓝电话牌可读",
        },
        {
            "map": "skyscraper_c2",
            "target": "c2_detail_newspaper2",
            "model": "models/props_street/newspaper_dispensers.mdl",
            "origin": "1580 2380 378.318",
            "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "广场西侧、行李箱西边 150.0；四台并排报刊箱，实拍可读 The Times 等标签",
        },
        {
            "map": "wheat_c1",
            "target": "wheat_detail_haystack",
            "model": "models/props/de_inferno/hay_bail_stack.mdl",
            "origin": "1700 2510 521.152",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "拖拉机北侧 150.0；方形草垛堆，实拍落地、比例正常",
        },
        {
            "map": "wheat_c1",
            "target": "wheat_detail_gas_pump",
            "model": "models/props_equipment/gas_pump.mdl",
            "origin": "1820 2570 519.755",
            "yaw": 180,
            "classname": "prop_dynamic_override",
            "note": "拖拉机东北侧约 170、草垛东侧约 137；老式农用油泵，实拍灰色泵体+黑软管",
        },
    ],
    "bsp_deltas": [
        {"map": "skyscraper_c1", "before": 28832427, "after": 28889374, "delta": 56947},
        {"map": "skyscraper_c2", "before": 33559293, "after": 33612916, "delta": 53623},
        {"map": "wheat_c1", "before": 15194740, "after": 15231703, "delta": 36963},
    ],
    "bsp_delta_total": 147533,
    "bsp_delta_percent": 0.0663,
    "install_json": "reports/all_maps_detail_round16_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round16_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round16_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round16_20261123.json",
    "candidates_json": "reports/all_maps_detail_round16_candidates_20261123.json",
    "smoke_log": smoke_log,
    "smoke_passed": 3,
    "smoke_failed": 0,
    "contact": "reports/walk_run/round16_details_contact_20261123.jpg",
    "screenshots": [
        "reports/walk_run/round16_c1e_a.png",
        "reports/walk_run/round16_c2b_a.png",
        "reports/walk_run/round16_wheat_a.png",
    ],
    "discarded": [
        "reports/walk_run/round16_c1_a.png",
        "reports/walk_run/round16_c1b_a.png",
        "reports/walk_run/round16_c1c_a.png",
        "reports/walk_run/round16_c1d_a.png",
        "reports/walk_run/round16_c2_a.png",
    ],
    "island_vpk": {
        "size": 51885317,
        "sha256": "5A005275B8D68C37421F3898FD7422A7F65F7E17B1BFFB10342025E28E2417FB",
        "note": "本轮不动海岛；VPK 保持第十五批终态，工作区/addons/pack 三包同哈希，包内三张 BSP 与工作区一致",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0；c1/c2/wheat PVS 哈希未变、未变 lump 40，smoke 3/3 PASS。BSP 增量 147,533 B（+0.0663%），原因是 rebuild_bsp 每次追加整份 ENTITIES 文本而非只追加新增块。c1 实拍为柱式电话亭，非封闭大亭，广角下不显眼；c2 四台报刊箱清晰；wheat 草垛与油泵均落地、未被拖拉机遮挡。",
}

FINAL.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("WRITE", FINAL)
print("rounds", data["rounds"], "props", data["total_added_props"],
      "size", data["total_bsp_size_final"], "delta", data["total_bsp_delta"],
      "pct", data["total_bsp_delta_percent"])
