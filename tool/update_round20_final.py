# -*- coding: utf-8 -*-
"""把第二十批结果并入总 JSON，保持顶层汇总、map_totals、rounds 一致。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round20_verify_20261123.json"

data = json.loads(FINAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

# 顶层汇总切到第二十批终态
data["generated_at"] = "2026-11-23T08:53:00+08:00"
data["rounds"] = 20
data["total_added_props"] = 114
data["total_bsp_size_final"] = 223611185
data["total_bsp_delta"] = 5171689
data["total_bsp_delta_percent"] = 2.3676
data["total_pvs_bytes"] = 32439014
data["all_pvs_same"] = True
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True

# 累计计数口径：VMF 中带 detail 的 targetname 为 112 个，另有两台第一轮加入的旧车不以 detail 命名
data["count_audit"] = {
    "detail_targets_in_vmf": 112,
    "non_detail_added_entities": 2,
    "non_detail_targets": ["c2_abandoned_taxi", "c3_abandoned_hatch"],
    "total_added_props": 114,
    "note": "112 个 detail targetname + c2 出租车、c3 掀背车 = 114；两台车为第一轮加入，命名不含 detail",
}
data["source_fixes"] = [
    {
        "file": "maps/campaign/island_c3.vmf",
        "issue": "generator_switch_01 实体缺右花括号，后续 12 个 detail 实体被嵌套",
        "fix": "补上右花括号，324 个 entity 头全部为顶层块",
        "backup": "maps/_all_details_vmf_bracefix_20261123/island_c3.vmf.before-bracefix.vmf",
        "bsp_touched": False,
    }
]

# map_totals 直接用第二十批校验结果覆盖，避免手抄偏差
data["map_totals"] = verify["map_totals"]

smoke = "reports/walk_run/smoke_round20_20261123.log"
if smoke not in data["smoke_logs"]:
    data["smoke_logs"].append(smoke)

# 历史轮次摘要补第二十批
data.setdefault("historical", {})["round20"] = (
    "地铁站台候车角落 + 迷宫广场废弃购物车；m1 红椅从 -1280 -950 改到蓝长椅西侧 -1450 -1100，m2 绿轮式垃圾桶，m3 棕色行李箱，maze 购物车"
)
data["historical"]["round20_json"] = "reports/all_maps_detail_round20_install_20261123.json"

# FPS 说明同步到第二十批
if isinstance(data.get("regression"), dict):
    data["regression"]["fps_note"] = (
        "FPS 回归只覆盖前四批 20 个实体；第五/第六/第七批共 36 个小件、第八批 9 个、第九批 7 个、"
        "第十批 3 个、第十一批 3 个、第十二批 4 个、第十三批 4 个、第十四批 4 个、第十五批 4 个、"
        "第十六批 4 个、第十七批 4 个、第十八批 4 个、第十九批 4 个、第二十批 4 个都没有重跑 FPS。"
    )

data["round20"] = {
    "scope": "地铁站台候车角落 + 迷宫广场废弃购物车：metro_c1/c2/c3 + maze_alone 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "metro_c1",
            "target": "m1_detail_lobbychair",
            "model": "models/props_interiors/chairlobby01.mdl",
            "origin": "-1450 -1100 -669.458",
            "yaw": 35,
            "classname": "prop_dynamic_override",
            "note": "站台上层、蓝色长椅西侧约 150.0；红色候车扶手椅，四脚贴地；初版 -1130 -1570 与 -1280 -950 均被柱/墙夹住，最终移到蓝长椅西侧",
        },
        {
            "map": "metro_c2",
            "target": "m2_detail_streetbin",
            "model": "models/props_street/trashbin01.mdl",
            "origin": "-2210 350 -669.721",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "站台开阔区、封闭商业亭旁约 130.0；绿色带盖轮式垃圾桶，桶盖/轮子清楚",
        },
        {
            "map": "metro_c3",
            "target": "m3_detail_luggage3",
            "model": "models/props_unique/airport/luggage3.mdl",
            "origin": "-2300 380 -668.535",
            "yaw": 70,
            "classname": "prop_dynamic_override",
            "note": "站台东段、圆柱电话亭西侧约 150.0；棕色硬壳行李箱，贴地，近景可读",
        },
        {
            "map": "maze_alone",
            "target": "maze_detail_cart",
            "model": "models/props_urban/shopping_cart001.mdl",
            "origin": "2100 2250 2.35",
            "yaw": 20,
            "classname": "prop_dynamic_override",
            "note": "广场东南角、垃圾堆北侧约 150.0；废弃购物车，篮体/轮子近景清楚，与绿长椅/垃圾袋成组",
        },
    ],
    "bsp_deltas": [
        {"map": "metro_c1", "before": 16264507, "after": 16344432, "delta": 79925, "ent_before": 79595, "ent_after": 79920},
        {"map": "metro_c2", "before": 23357285, "after": 23447009, "delta": 89724, "ent_before": 89397, "ent_after": 89713},
        {"map": "metro_c3", "before": 22316544, "after": 22394098, "delta": 77554, "ent_before": 77232, "ent_after": 77554},
        {"map": "maze_alone", "before": 22561806, "after": 22625896, "delta": 64090, "ent_before": 63774, "ent_after": 64088},
    ],
    "total_bsp_delta_round20": 311293,
    "total_bsp_after_round20": 223611185,
    "total_bsp_delta_percent": 0.1394,
    "cumulative_delta_bytes": 5171689,
    "cumulative_delta_percent": 2.3676,
    "install_json": "reports/all_maps_detail_round20_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round20_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round20_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round20_20261123.json",
    "candidates_json": "reports/all_maps_detail_round20_candidates_20261123.json",
    "smoke_log": smoke,
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round20_m1_lobbychair_final_a.png",
        "reports/walk_run/round20_m1_lobbychair_close_a.png",
        "reports/walk_run/round20_m2_streetbin6_a.png",
        "reports/walk_run/round20_m2_streetbin6_b.png",
        "reports/walk_run/round20_m3_luggage3_a.png",
        "reports/walk_run/round20_m3_luggage3_close_a.png",
        "reports/walk_run/round20_maze_cart3_b.png",
        "reports/walk_run/round20_maze_cart4_a.png",
        "reports/walk_run/round20_details_contact_20261123.jpg",
    ],
    "discarded": [
        "reports/walk_run/round20_m1_lobbychair_a.png",
        "reports/walk_run/round20_m1_lobbychair2_a.png",
        "reports/walk_run/round20_m1_topdiag_a.png",
        "reports/walk_run/round20_m2_streetbin_test_a.png",
        "reports/walk_run/round20_m2_streetbin2_a.png",
        "reports/walk_run/round20_m2_streetbin3_b.png",
        "reports/walk_run/round20_m2_streetbin4_a.png",
        "reports/walk_run/round20_m2_streetbin5_a.png",
        "reports/walk_run/round20_m2_streetbin5_b.png",
        "reports/walk_run/round20_m1_lobbychair3_a.png",
        "reports/walk_run/round20_m1_lobbychair3_b.png",
        "reports/walk_run/round20_m1_lobbychair4_a.png",
        "reports/walk_run/round20_m1_lobbychair4_b.png",
        "reports/walk_run/round20_m1_lobbychair5_a.png",
        "reports/walk_run/round20_m1_lobbychair5_b.png",
        "reports/walk_run/round20_m1_lobbychair_final_b.png",
        "reports/walk_run/round20_m1_lobbychair_close_b.png",
        "reports/walk_run/round20_m3_luggage3_close_b.png",
        "reports/walk_run/round20_maze_cart_a.png",
        "reports/walk_run/round20_maze_cart_b.png",
    ],
    "vpk": {
        "bytes": 51942533,
        "sha256": "E36B10BC5DE03565197C3498440070546AE5D1DB27FE39E2A99D61A809D7E3A3",
        "note": "第二十批不动海岛，VPK 保持第十八批值；工作区/addons/pack 三包同哈希",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；第二十批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。m1 两次换点后最终落在蓝长椅西侧 -1450 -1100；m2 trashbin01 实拍为绿色带盖轮式桶。",
    "status": "4/4 smoke PASS；13 flags 全 true",
}

FINAL.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("WRITE", FINAL)
print("rounds", data["rounds"], "props", data["total_added_props"], "bsp", data["total_bsp_size_final"], "delta", data["total_bsp_delta"])
