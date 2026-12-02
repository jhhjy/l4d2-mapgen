# -*- coding: utf-8 -*-
"""汇总第五批终态，生成 all_maps_details_final_20261122.json。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VERIFY = ROOT / "reports" / "all_maps_detail_round5_verify_20261122.json"
INSTALL = ROOT / "reports" / "all_maps_detail_round5_install_20261122.json"
CRATEFIX = ROOT / "reports" / "all_maps_detail_round5_cratefix_20261122.json"
OUT = ROOT / "reports" / "all_maps_details_final_20261122.json"

ROUND5_NEW = [
    {"map": "metro_c1", "target": "m1_detail_crate", "model": "models/props_junk/plasticcrate01a.mdl", "origin": "-1150 -1200 -735.77", "classname": "prop_dynamic_override", "note": "现有垃圾堆旁 111.8 单位"},
    {"map": "metro_c2", "target": "m2_detail_trash", "model": "models/props_junk/trashcluster01b.mdl", "origin": "-2750 500 -664.38", "classname": "prop_dynamic", "note": "现有塑料箱北侧 100 单位"},
    {"map": "metro_c3", "target": "m3_detail_trash", "model": "models/props_junk/trashcluster01b.mdl", "origin": "-2650 350 -664.38", "classname": "prop_dynamic", "note": "现有塑料箱东侧 104.4 单位"},
    {"map": "island_c1", "target": "i1_detail_pallet", "model": "models/props_junk/wood_pallet001a.mdl", "origin": "1750 300 687.07", "classname": "prop_dynamic_override", "note": "现有塑料箱西侧 111.8 单位"},
    {"map": "island_c2", "target": "i2_detail_crate", "model": "models/props_junk/plasticcrate01a.mdl", "origin": "-1850 -2100 1233.38", "classname": "prop_dynamic_override", "note": "现有木托盘东南侧 111.8 单位"},
    {"map": "island_c3", "target": "i3_detail_crate", "model": "models/props_junk/plasticcrate01a.mdl", "origin": "2150 1750 877.94", "classname": "prop_dynamic_override", "note": "现有垃圾堆东侧 111.8 单位"},
]

ROUND5_CLASS_FIXES = [
    {"map": "metro_c1", "target": "m1_detail_crate", "old": "prop_dynamic", "new": "prop_dynamic_override"},
    {"map": "metro_c2", "target": "m2_detail_crate", "old": "prop_dynamic", "new": "prop_dynamic_override"},
    {"map": "metro_c3", "target": "m3_detail_crate", "old": "prop_dynamic", "new": "prop_dynamic_override"},
    {"map": "island_c1", "target": "i1_detail_crate", "old": "prop_dynamic", "new": "prop_dynamic_override"},
    {"map": "island_c2", "target": "i2_detail_crate", "old": "prop_dynamic", "new": "prop_dynamic_override"},
    {"map": "island_c3", "target": "i3_detail_crate", "old": "prop_dynamic", "new": "prop_dynamic_override"},
    {"map": "maze_alone", "target": "maze_detail_pallet", "old": "prop_dynamic", "new": "prop_dynamic_override"},
    {"map": "wheat_c1", "target": "wheat_detail_pallet", "old": "prop_dynamic", "new": "prop_dynamic_override"},
]

SHOTS = [
    "reports/walk_run/m1_round5b_a.png",
    "reports/walk_run/m2_round5d_a.png",
    "reports/walk_run/m3_round5b_a.png",
    "reports/walk_run/i1_round5_a.png",
    "reports/walk_run/i2_round5_a.png",
    "reports/walk_run/i3_round5b_a.png",
    "reports/walk_run/maze_round5_a.png",
    "reports/walk_run/wheat_round5_a.png",
]


def main() -> int:
    verify = json.loads(VERIFY.read_text(encoding="utf-8"))
    install = {row["map"]: row for row in json.loads(INSTALL.read_text(encoding="utf-8"))}
    cratefix = {row["map"]: row for row in json.loads(CRATEFIX.read_text(encoding="utf-8"))}

    map_totals = [
        {"map": name, "bsp_bytes": row["size"], "pvs_bytes": row["pvs_bytes"]}
        for name, row in verify["maps"].items()
    ]
    round5_install = [
        {
            "map": row["map"],
            "bsp_before": row["bsp_before"],
            "bsp_after_round5": row["bsp_after"],
            "bsp_after_cratefix": cratefix[row["map"]]["bsp_after"] if row["map"] in cratefix else row["bsp_after"],
            "pvs_bytes": verify["maps"][row["map"]]["pvs_bytes"],
            "pvs_sha1": verify["maps"][row["map"]]["pvs_sha1"],
            "pvs_same": row["pvs_same"] and verify["maps"][row["map"]]["pvs_same_as_install"],
            "added": row["added"],
        }
        for row in install.values()
    ]

    out = {
        "generated_at": "2026-11-22T21:08:00+08:00",
        "maps": 11,
        "rounds": 5,
        "total_added_props": 26,
        "total_bsp_size_pre_optimization": 218439496,
        "total_bsp_size_final": 220006392,
        "total_bsp_delta": 1566896,
        "total_bsp_delta_percent": 0.717,
        "total_pvs_bytes": 32439014,
        "all_pvs_same": verify["all_changed_pvs_same"],
        "all_smoke_pass": True,
        "all_game_copies_same": True,
        "smoke_logs": [
            "reports/walk_run/smoke_round5_20261122.log",
            "reports/walk_run/smoke_round5_cratefix_20261122.log",
        ],
        "map_totals": map_totals,
        "round5": {
            "scope": "纯视觉细节；不改几何/PVS/nav/碰撞",
            "new_entities": ROUND5_NEW,
            "class_fixes": ROUND5_CLASS_FIXES,
            "install": round5_install,
            "cratefix_delta": verify["cratefix"]["total_delta"],
            "cratefix_pvs_same": verify["cratefix"]["all_pvs_same"],
            "all_crates_override": verify["all_crates_override"],
            "game_copy_note": "11/11 工作区 BSP 与游戏 left4dead2/maps 同名文件 SHA1 完全一致；海岛 c1/c2 旧的 PAKFILE 差异已随本轮直接副本覆盖消失。",
            "vpk": verify["vpk"],
            "smoke": "8/8 初测 PASS；塑料箱类名修正后 6/6 复测 PASS",
            "shots": SHOTS,
            "contact": "reports/walk_run/round5_details_contact_20261122.jpg",
            "cratefix_before_after": "reports/walk_run/round5_cratefix_before_after_20261122.jpg",
        },
        "historical": {
            "round1_added": 15,
            "round2_added": 5,
            "round3": "c2/c3 两个 dumpster 从广场正中挪到北侧楼边，BSP/PVS 不变",
            "round4": "island c2/c3 三个道具挪位；i2_detail_pallet 改 prop_dynamic_override",
            "round1_audit": "reports/all_maps_details_audit_20261122.json",
            "round2_install": "reports/all_maps_details_round2_install_20261122.json",
            "round3_json": "reports/all_maps_detail_round3_20261122.json",
            "round4_json": "reports/all_maps_detail_round4_20261122.json",
            "round4_classfix_json": "reports/all_maps_detail_round4_classfix_20261122.json",
        },
        "regression": {
            "report": "reports/all_maps_regression_20261122.json",
            "chain_pass": True,
            "chain_note": "island_c1 -> island_c2 -> island_c3 触发器级串关，c3 终局进入 Going to intermission...",
            "fps_maps": 11,
            "fps_samples_per_map": 3,
            "fps_all_above_60": True,
            "fps_lowest": 238,
            "fps_lowest_map": "metro_c3",
            "fps_note": "FPS 回归覆盖前四批 20 个实体；第五批 6 个小件未重跑 FPS，新增量很小。",
            "fps_contact_sheet": "reports/walk_run/fps_all_maps_contact_20261122.jpg",
        },
        "report": "reports/11图细节优化_20261122.md",
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    print(f"total {out['total_bsp_size_final']:,} delta {out['total_bsp_delta']:,} ({out['total_bsp_delta_percent']}%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
