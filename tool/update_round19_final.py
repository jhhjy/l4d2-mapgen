# -*- coding: utf-8 -*-
"""把第十九批结果并入总 JSON，保持顶层汇总、map_totals、rounds 一致。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round19_verify_20261123.json"

data = json.loads(FINAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

data["generated_at"] = "2026-11-23T07:31:00+08:00"
data["rounds"] = 19
data["total_added_props"] = 110
data["total_bsp_size_final"] = 223299892
data["total_bsp_delta"] = 4860396
data["total_bsp_delta_percent"] = 2.2251
data["total_pvs_bytes"] = 32439014
data["all_pvs_same"] = True
data["all_smoke_pass"] = True
data["all_game_copies_same"] = True

# map_totals 用第十九批终态覆盖
data["map_totals"] = verify["map_totals"]

smoke = "reports/walk_run/smoke_round19_20261123.log"
if smoke not in data["smoke_logs"]:
    data["smoke_logs"].append(smoke)

data.setdefault("historical", {})["round19"] = (
    "地铁站台蓝色座椅/封闭商业亭/圆柱电话亭 + 迷宫绿色金属长椅；m2 商业亭从被柱挡的 -2540 430 移到开阔区 -2210 220，maze 空花坛换 bench001"
)
data["historical"]["round19_json"] = "reports/all_maps_detail_round19_install_20261123.json"

if isinstance(data.get("regression"), dict):
    data["regression"]["fps_note"] = (
        "FPS 回归只覆盖前四批 20 个实体；第五/第六/第七批共 36 个小件、第八批 9 个、第九批 7 个、"
        "第十批 3 个、第十一批 3 个、第十二批 4 个、第十三批 4 个、第十四批 4 个、第十五批 4 个、"
        "第十六批 4 个、第十七批 4 个、第十八批 4 个、第十九批 4 个都没有重跑 FPS。"
    )

data["round19"] = {
    "scope": "地铁站台蓝色座椅/封闭商业亭/圆柱式机场电话亭 + 迷宫绿色金属长椅；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "metro_c1",
            "target": "m1_detail_bench_indoor",
            "model": "models/props_trainstation/bench_indoor001a.mdl",
            "origin": "-1300 -1100 -651.61",
            "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "站台上层、木箱西侧约 150.0；蓝色站台座椅，四脚落地，和原站台长椅形成两排候车座",
        },
        {
            "map": "metro_c2",
            "target": "m2_detail_kiosk",
            "model": "models/props_mall/mall_kiosk.mdl",
            "origin": "-2210 220 -671.2",
            "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "站台开阔区、原站台长椅东侧约 160.3；黑色卷帘门+木柜台商业亭；初版 -2540 430 被柱体挡，实拍确认后移位重装",
        },
        {
            "map": "metro_c3",
            "target": "m3_detail_phonebooth",
            "model": "models/props_unique/airport/phone_booth_airport.mdl",
            "origin": "-2450 380 -670.503",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "站台东段、原站台长椅西侧约 150.0；圆柱式机场电话亭，正面黄色听筒/按键面板/投币口可读，底部贴地",
        },
        {
            "map": "maze_alone",
            "target": "maze_detail_bench",
            "model": "models/props_urban/bench001.mdl",
            "origin": "1950 2400 1.5",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场东南角、垃圾堆北侧约 150.0；绿色金属长椅，与第十八批轮式垃圾桶组成休息角；初版空花坛已弃用",
        },
    ],
    "bsp_deltas": [
        {"map": "metro_c1", "before": 16184910, "after": 16264507, "delta": 79597, "ent_before": 79262, "ent_after": 79595},
        {"map": "metro_c2", "before": 23267888, "after": 23357285, "delta": 89397, "ent_before": 89088, "ent_after": 89397},
        {"map": "metro_c3", "before": 22239298, "after": 22316544, "delta": 77246, "ent_before": 76898, "ent_after": 77232},
        {"map": "maze_alone", "before": 22498029, "after": 22561806, "delta": 63777, "ent_before": 63469, "ent_after": 63774},
    ],
    "total_bsp_delta_round19": 310017,
    "total_bsp_after_round19": 223299892,
    "total_bsp_delta_percent": 0.1390,
    "cumulative_delta_bytes": 4860396,
    "cumulative_delta_percent": 2.2251,
    "install_json": "reports/all_maps_detail_round19_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round19_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round19_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round19_20261123.json",
    "candidates_json": "reports/all_maps_detail_round19_candidates_20261123.json",
    "smoke_log": smoke,
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round19_m1_bench_a.png",
        "reports/walk_run/round19_m2_kiosk_final_a.png",
        "reports/walk_run/round19_m2_kiosk_final_b.png",
        "reports/walk_run/round19_m3_phone_final_a.png",
        "reports/walk_run/round19_m3_phone_close2_a.png",
        "reports/walk_run/round19_maze_bench_a.png",
        "reports/walk_run/round19_maze_bench_b.png",
        "reports/walk_run/round19_details_contact_20261123.jpg",
    ],
    "discarded": [
        "reports/walk_run/round19_m1_bench_b.png",
        "reports/walk_run/round19_m2_kiosk_a.png",
        "reports/walk_run/round19_m2_kiosk_b.png",
        "reports/walk_run/round19_m2_kiosk_rev_a.png",
        "reports/walk_run/round19_m2_kiosk_south_a.png",
        "reports/walk_run/round19_m2_kiosk_north_a.png",
        "reports/walk_run/round19_m3_phone_a.png",
        "reports/walk_run/round19_m3_phone_b.png",
        "reports/walk_run/round19_m3_phone_close_a.png",
        "reports/walk_run/round19_maze_planter_a.png",
        "reports/walk_run/round19_maze_planter_b.png",
        "reports/walk_run/round19_maze_planter2_a.png",
        "reports/walk_run/round19_maze_planter2_b.png",
    ],
    "vpk": {
        "bytes": 51942533,
        "sha256": "E36B10BC5DE03565197C3498440070546AE5D1DB27FE39E2A99D61A809D7E3A3",
        "note": "第十九批不动海岛，VPK 保持第十八批值；工作区/addons/pack 三包同哈希，包内三张 BSP 与工作区一致",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；第十九批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。m2 初版 -2540 430 被柱体挡，回滚后移到 -2210 220；maze 初版 planter001_128 实拍为空混凝土盆，换 bench001。",
    "status": "4/4 smoke PASS；14 flags 全 true",
}

FINAL.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("WRITE", FINAL)
print("rounds", data["rounds"], "props", data["total_added_props"], "bsp", data["total_bsp_size_final"], "delta", data["total_bsp_delta"])
