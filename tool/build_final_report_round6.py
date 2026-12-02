# -*- coding: utf-8 -*-
"""把第六批结果并入 11 图最终汇总 JSON（六轮终态）。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round6_verify_20261122.json"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round6_20261122.json"

# 第六批实体说明，坐标以安装计划为准。
NOTES = {
    "c1_detail_pallet": "广场西侧，yaw 38，离最近道具 153.4",
    "c2_detail_pallet": "原垃圾箱/出租车旁，yaw 17，离最近道具 160.7",
    "c3_detail_tire": "长椅旁人行道，yaw 0，离最近道具 155.6",
    "i1_detail_tire": "原托盘/塑料箱西侧草地，yaw 0，离最近道具 160.3",
    "i2_detail_trash": "原托盘/塑料箱旁土路，yaw 73，离最近道具 162.6",
    "i3_detail_pallet": "原垃圾堆/轮胎/箱旁，yaw 28，离最近道具 159.1",
    "wheat_detail_tire": "原木托盘旁农场土路，yaw 0，离最近道具 159.1",
    "wheat_detail_hay2": "原草垛旁，yaw 62，离最近道具 159.1",
}


def main() -> int:
    d = json.loads(FINAL.read_text(encoding="utf-8"))
    verify = json.loads(VERIFY.read_text(encoding="utf-8"))
    plan = json.loads(PLAN.read_text(encoding="utf-8"))

    new_entities = []
    for map_name, cfg in plan["maps"].items():
        for item in cfg["add"]:
            new_entities.append({
                "map": map_name,
                "target": item["target"],
                "model": item["model"],
                "origin": f"{item['x']:g} {item['y']:g} {item['z']:g}",
                "classname": item["classname"],
                "yaw": item["yaw"],
                "note": NOTES.get(item["target"], ""),
            })

    d["generated_at"] = "2026-11-22T22:10:00+08:00"
    d["rounds"] = 6
    d["total_added_props"] = 34
    d["total_bsp_size_final"] = verify["total_bsp_size"]
    d["total_bsp_delta"] = verify["total_bsp_size"] - d["total_bsp_size_pre_optimization"]
    d["total_bsp_delta_percent"] = round(d["total_bsp_delta"] / d["total_bsp_size_pre_optimization"] * 100, 4)
    d["total_pvs_bytes"] = verify["total_pvs_bytes"]
    d["all_pvs_same"] = True
    d["all_smoke_pass"] = True
    d["all_game_copies_same"] = True
    d["smoke_logs"] = [
        "reports/walk_run/smoke_round5_20261122.log",
        "reports/walk_run/smoke_round5_cratefix_20261122.log",
        "reports/walk_run/smoke_round6_20261122.log",
    ]
    d["map_totals"] = [
        {"map": name, "bsp_bytes": row["size"], "pvs_bytes": row["pvs_bytes"]}
        for name, row in verify["maps"].items()
    ]
    d["round6"] = {
        "scope": "低密度 7 图补点；不改几何/PVS/nav/碰撞",
        "density_basis": {
            "wheat_c1": 2,
            "island_c1": 4,
            "island_c2": 4,
            "island_c3": 5,
            "skyscraper_c1": 8,
            "skyscraper_c2": 8,
            "skyscraper_c3": 8,
            "metro_c1": 18,
            "metro_c2": 19,
            "metro_c3": 18,
            "maze_alone": 82,
        },
        "new_entities": new_entities,
        "install": "reports/all_maps_detail_round6_install_20261122.json",
        "verify": "reports/all_maps_detail_round6_verify_20261122.json",
        "bsp_delta": 266020,
        "pvs_same": True,
        "non_entity_lumps_same": True,
        "smoke": "7/7 PASS",
        "smoke_log": "reports/walk_run/smoke_round6_20261122.log",
        "vpk": {
            "size": verify["vpk"]["size"],
            "sha256": verify["vpk"]["sha256"],
            "addon_same": verify["vpk"]["same"],
            "inner": verify["vpk"]["inner"],
        },
        "shots": [
            "reports/walk_run/c1_round6_a.png",
            "reports/walk_run/c2_round6_a.png",
            "reports/walk_run/c3_round6_a.png",
            "reports/walk_run/i1_round6_a.png",
            "reports/walk_run/i2_round6_a.png",
            "reports/walk_run/i3_round6_a.png",
            "reports/walk_run/wheat_round6_a.png",
            "reports/walk_run/wheat_round6_b.png",
        ],
        "contact": "reports/walk_run/round6_details_contact_20261122.jpg",
    }
    d["historical"]["round5"] = "metro/island 六图各补 1 件 + 8 个类名修正"
    d["historical"]["round6"] = "密度审计后只补低密度 7 图：高楼 3、海岛 3、农场 2，共 8 件"
    d["historical"]["round6_json"] = "reports/all_maps_detail_round6_install_20261122.json"
    d["report"] = "reports/11图细节优化_20261122.md"

    FINAL.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {FINAL}")
    print(f"rounds={d['rounds']} props={d['total_added_props']} BSP={d['total_bsp_size_final']:,} "
          f"delta={d['total_bsp_delta']:,} pct={d['total_bsp_delta_percent']} PVS={d['total_pvs_bytes']:,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
