# -*- coding: utf-8 -*-
"""把第八批数据合并进总汇总 JSON。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round8_verify_20261122.json"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round8_20261122.json"

BSP_BEFORE = {
    "skyscraper_c1": 28663510,
    "skyscraper_c2": 33400367,
    "skyscraper_c3": 35233924,
    "metro_c1": 16026701,
    "metro_c2": 23090026,
    "metro_c3": 22085809,
    "island_c1": 7220022,
    "island_c2": 7479631,
    "island_c3": 10233130,
    "wheat_c1": 14981618,
}


def main() -> int:
    final = json.loads(FINAL.read_text(encoding="utf-8"))
    verify = json.loads(VERIFY.read_text(encoding="utf-8"))
    plan = json.loads(PLAN.read_text(encoding="utf-8"))

    final["generated_at"] = "2026-11-22T23:30:00+08:00"
    final["rounds"] = 8
    final["total_added_props"] = 65
    final["total_bsp_size_pre_optimization"] = 218439496
    final["total_bsp_size_final"] = verify["total_bsp_size"]
    final["total_bsp_delta"] = final["total_bsp_size_final"] - 218439496
    final["total_bsp_delta_percent"] = round(final["total_bsp_delta"] / 218439496 * 100, 4)
    final["total_pvs_bytes"] = verify["total_pvs_bytes"]
    final["all_pvs_same"] = verify["all_changed_pvs_same"]
    final["all_smoke_pass"] = verify["smoke"]["passed"] == 10 and verify["smoke"]["failed"] == 0
    final["all_game_copies_same"] = verify["all_changed_game_same"]
    final["map_totals"] = [
        {
            "map": name,
            "bsp_bytes": row["size"],
            "pvs_bytes": row["pvs_bytes"],
        }
        for name, row in verify["maps"].items()
    ]

    logs = final.setdefault("smoke_logs", [])
    if "reports/walk_run/smoke_round8_20261122.log" not in logs:
        logs.append("reports/walk_run/smoke_round8_20261122.log")

    new_entities = []
    for map_name, cfg in plan["maps"].items():
        for item in cfg["add"]:
            new_entities.append(
                {
                    "map": map_name,
                    "target": item["target"],
                    "model": item["model"],
                    "origin": f"{item['x']:g} {item['y']:g} {item['z']:g}",
                    "yaw": item["yaw"],
                    "classname": item["classname"],
                }
            )

    final["round8"] = {
        "scope": "9 图各补 1 件生活/施工痕迹；c1 换报刊架；只改 ENTITIES",
        "new_entities": new_entities,
        "new_entity_count": len(new_entities),
        "replacement": plan["replacements"][0],
        "replacement_count": 1,
        "bsp_deltas": [
            {
                "map": name,
                "before": BSP_BEFORE[name],
                "after": verify["maps"][name]["size"],
                "delta": verify["maps"][name]["size"] - BSP_BEFORE[name],
            }
            for name in BSP_BEFORE
        ],
        "install_json": "reports/all_maps_detail_round8_install_20261122.json",
        "verify_json": "reports/all_maps_detail_round8_verify_20261122.json",
        "points_json": "reports/all_maps_detail_round8_points_20261122.json",
        "smoke_log": "reports/walk_run/smoke_round8_20261122.log",
        "smoke_passed": verify["smoke"]["passed"],
        "smoke_failed": verify["smoke"]["failed"],
        "island_vpk": {
            "size": verify["vpk"]["size"],
            "sha256": verify["vpk"]["sha256"],
            "inner": verify["vpk"]["inner"],
        },
        "screenshots": [
            "round8_c1b_a.png",
            "round8_c1c_a.png",
            "round8_c2_a.png",
            "round8_c3_a.png",
            "round8_m1_a.png",
            "round8_m2_a.png",
            "round8_m3_a.png",
            "round8_i1_a.png",
            "round8_i2_a.png",
            "round8_i3_a.png",
            "round8_wheat_a.png",
        ],
        "contact": "reports/walk_run/round8_details_contact_20261122.jpg",
        "note": (
            "c1 的 booth01 红色卡座已换成 newspaper_dispensers 报刊架并移位；"
            "迷宫已有 84 个 prop，本批不再加。9 个新增实体全部 prop_dynamic_override / solid=0。"
        ),
    }
    final["report"] = "reports/11图细节优化_20261122.md"
    FINAL.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"[WRITE] {FINAL} rounds={final['rounds']} props={final['total_added_props']} "
        f"BSP={final['total_bsp_size_final']:,} delta={final['total_bsp_delta']:,} "
        f"{final['total_bsp_delta_percent']}%"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
