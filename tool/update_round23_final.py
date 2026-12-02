# -*- coding: utf-8 -*-
"""把第二十三批结果合并进 11 图总 JSON，并同步更新总量、计数与 smoke 日志。"""
from __future__ import annotations

import json
from pathlib import Path

# 总 JSON 与第二十三批终态校验文件路径
ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round23_verify_20261123.json"
INSTALL = ROOT / "reports" / "all_maps_detail_round23_install_20261123.json"

# 读入总 JSON、校验结果与安装记录
data = json.loads(FINAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))
install = json.loads(INSTALL.read_text(encoding="utf-8"))

# 顶层汇总字段：23 轮、126 件、224,457,907 B
data["generated_at"] = "2026-11-23T11:50:00+08:00"
data["rounds"] = 23
data["total_added_props"] = 126
data["total_bsp_size_final"] = 224457907
data["total_bsp_delta"] = 6018411
data["total_bsp_delta_percent"] = 2.7552

# 追加第二十三批 smoke 日志
data["smoke_logs"].append("reports/walk_run/smoke_round23_20261123.log")

# 用校验结果里的最新四图体积/PVS 覆盖 map_totals 对应项
latest = {m["map"]: m for m in verify["map_totals"]}
for item in data["map_totals"]:
    if item["map"] in ("metro_c1", "metro_c2", "metro_c3", "maze_alone"):
        item.update(latest[item["map"]])

# 计数字段：124 个 detail target + 2 台旧车 = 126
data["count_audit"]["detail_targets_in_vmf"] = 124
data["count_audit"]["total_added_props"] = 126
data["count_audit"]["note"] = "124 个 detail targetname + c2 出租车、c3 掀背车 = 126；两台车为第一轮加入，命名不含 detail"

# 第二十三批完整记录
data["round23"] = {
    "scope": "地铁三图站台清洁/陈列/木料车 + 迷宫招租牌：metro_c1/c2/c3 + maze_alone 各补 1 件；只改 ENTITIES",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "metro_c1",
            "target": "m1_detail_mopbucket",
            "model": "models/props_unique/mopbucket01.mdl",
            "origin": "-1180 -1020 -669.5",
            "yaw": 30,
            "classname": "prop_dynamic_override",
            "note": "站台白色立柱东侧、木箱西南约 85、蓝长椅北约 95；黄色拖把桶/清洁车在立柱旁空地，避开原行李推车遮挡",
        },
        {
            "map": "metro_c2",
            "target": "m2_detail_display",
            "model": "models/props_mall/mall_display_06.mdl",
            "origin": "-2980 300 -669.375",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "站台西侧白色波纹墙前、自动售货机以西约 106；空商场衣架/陈列台贴墙摆放",
        },
        {
            "map": "metro_c3",
            "target": "m3_detail_metalcart",
            "model": "models/props_fairgrounds/metal_cart3.mdl",
            "origin": "-2040 350 -671.5",
            "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "主站台蓝长椅西侧约 120、饮水台西北约 190；木料手推车/平板车顺站台长轴摆放",
        },
        {
            "map": "maze_alone",
            "target": "maze_detail_rentsign",
            "model": "models/props_street/rent_sign2.mdl",
            "origin": "1900 1990 2.731",
            "yaw": 180,
            "classname": "prop_dynamic_override",
            "note": "广场东侧、木托盘北约 160、石柱前；LEASE 5,000 SQUARE FEET 招租牌正面朝东，字面完整可读",
        },
    ],
    "bsp_deltas": [
        {
            "map": r["map"],
            "before": r["bsp_before"],
            "after": r["bsp_after"],
            "delta": r["bsp_after"] - r["bsp_before"],
            "ent_before": r["ent_before"],
            "ent_after": r["ent_after"],
        }
        for r in install
    ],
    "total_bsp_delta_round23": 313847,
    "total_bsp_after_round23": 224457907,
    "total_bsp_delta_percent": 0.14,
    "cumulative_delta_bytes": 6018411,
    "cumulative_delta_percent": 2.7552,
    "install_json": "reports/all_maps_detail_round23_install_20261123.json",
    "verify_json": "reports/all_maps_detail_round23_verify_20261123.json",
    "points_json": "reports/all_maps_detail_round23_points_20261123.json",
    "plan_json": "reports/all_maps_detail_plan_round23_20261123.json",
    "candidates_json": "reports/all_maps_detail_round23_candidates_20261123.json",
    "smoke_log": "reports/walk_run/smoke_round23_20261123.log",
    "smoke_passed": 4,
    "smoke_failed": 0,
    "screenshots": [
        "reports/walk_run/round23_m1_mopbucket_final_a.png",
        "reports/walk_run/round23_m1_mopbucket_final_b.png",
        "reports/walk_run/round23_m2_display_final_a.png",
        "reports/walk_run/round23_m2_display_final_b.png",
        "reports/walk_run/round23_m3_metalcart_final_a.png",
        "reports/walk_run/round23_m3_metalcart_final_b.png",
        "reports/walk_run/round23_maze_rentsign_final_a.png",
        "reports/walk_run/round23_maze_rentsign_final_b.png",
        "reports/walk_run/round23_details_contact_20261123.jpg",
    ],
    "discarded": [
        "reports/walk_run/round23_m1_mopbucket_a.png",
        "reports/walk_run/round23_m1_mopbucket_b.png",
        "reports/walk_run/round23_m1_mopbucket2_a.png",
        "reports/walk_run/round23_m1_mopbucket2_b.png",
        "reports/walk_run/round23_m1_mopbucket3_a.png",
        "reports/walk_run/round23_m1_mopbucket3_b.png",
        "reports/walk_run/round23_m1_mopbucket4_a.png",
        "reports/walk_run/round23_m1_mopbucket4_b.png",
        "reports/walk_run/round23_m1_mopbucket5_b.png",
        "reports/walk_run/round23_m2_display_a.png",
        "reports/walk_run/round23_m2_display_b.png",
        "reports/walk_run/round23_m2_display2_a.png",
        "reports/walk_run/round23_m2_display2_b.png",
        "reports/walk_run/round23_m2_display3_a.png",
        "reports/walk_run/round23_m2_display3_b.png",
        "reports/walk_run/round23_m3_metalcart_a.png",
        "reports/walk_run/round23_m3_metalcart_b.png",
        "reports/walk_run/round23_m3_metalcart2_a.png",
        "reports/walk_run/round23_m3_metalcart2_b.png",
        "reports/walk_run/round23_m3_metalcart3_a.png",
        "reports/walk_run/round23_m3_metalcart3_b.png",
        "reports/walk_run/round23_m3_metalcart4_a.png",
        "reports/walk_run/round23_m3_metalcart4_b.png",
        "reports/walk_run/round23_m3_metalcart5_a.png",
        "reports/walk_run/round23_m3_metalcart5_b.png",
        "reports/walk_run/round23_maze_rentsign_a.png",
        "reports/walk_run/round23_maze_rentsign_b.png",
        "reports/walk_run/round23_maze_rentsign2_a.png",
        "reports/walk_run/round23_maze_rentsign2_b.png",
        "reports/walk_run/round23_maze_rentsign3_b.png",
    ],
    "vpk": {
        "bytes": 51942533,
        "sha256": "E36B10BC5DE03565197C3498440070546AE5D1DB27FE39E2A99D61A809D7E3A3",
        "note": "第二十三批不动海岛，VPK 保持第十八批值；工作区/addons/pack 三包同哈希",
    },
    "note": "4 个新增实体全部 prop_dynamic_override / solid=0 / modelscale=1.0 / fadedist=2000；第二十三批 smoke 4/4 PASS，PVS/几何/nav/碰撞未动。试拍期多次移动已回滚，最终为干净单次重装。",
    "status": "4/4 smoke PASS；13 flags 全 true",
}

# 写回格式化 JSON，保持中文可读
FINAL.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"[WRITE] {FINAL}")
print(f"rounds={data['rounds']} props={data['total_added_props']} total={data['total_bsp_size_final']}")
