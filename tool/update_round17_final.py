# -*- coding: utf-8 -*-
"""把第十七批写进总 JSON：17 轮 / 102 件 / 总 BSP 222,733,206。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round17_verify_20261123.json"
INSTALL = ROOT / "reports" / "all_maps_detail_round17_install_20261123.json"

d = json.loads(FINAL.read_text(encoding="utf-8"))
v = json.loads(VERIFY.read_text(encoding="utf-8"))
install = json.loads(INSTALL.read_text(encoding="utf-8"))

# 更新顶层终态字段
d["generated_at"] = "2026-11-23T05:45:00+08:00"
d["rounds"] = 17
d["total_added_props"] = 102
d["total_bsp_size_final"] = v["total_bsp_bytes"]
d["total_bsp_delta"] = v["cumulative_delta_bytes"]
d["total_bsp_delta_percent"] = v["cumulative_delta_percent"]
d["total_pvs_bytes"] = v["total_pvs_bytes"]
d["all_pvs_same"] = v["flags"]["all_pvs_same"]
d["all_smoke_pass"] = v["flags"]["smoke_4_of_4"]
d["all_game_copies_same"] = v["flags"]["all_game_copies_same"]
d["map_totals"] = v["map_totals"]
if "reports/walk_run/smoke_round17_20261123.log" not in d["smoke_logs"]:
    d["smoke_logs"].append("reports/walk_run/smoke_round17_20261123.log")

# 第十七批对象：保留落点、安装增量、实拍与 VPK 事实
d["round17"] = {
    "scope": "城市广场喷泉 + 高楼广场长椅 + 海岛营地草坪火烈鸟 + 农场移动旱厕",
    "new_entity_count": 4,
    "new_entities": [
        {
            "map": "skyscraper_c3",
            "target": "c3_detail_fountain",
            "model": "models/props_urban/fountain001.mdl",
            "origin": "1410 2050 381.5",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场中央偏西、luggage4 西侧 150.0；三层干涸喷泉，实拍尺度偏大但广场地标效果好",
        },
        {
            "map": "skyscraper_c1",
            "target": "c1_detail_bench",
            "model": "models/props_urban/bench002.mdl",
            "origin": "-2200 -2290 597.35",
            "yaw": 0,
            "classname": "prop_dynamic_override",
            "note": "广场垃圾堆西北侧 148.7；绿色金属长椅/野餐桌，实拍落地，旁有红行李堆",
        },
        {
            "map": "island_c1",
            "target": "i1_detail_flamingo",
            "model": "models/props_urban/plastic_flamingo001.mdl",
            "origin": "1110 140 684.2",
            "yaw": 45,
            "classname": "prop_dynamic_override",
            "note": "营地西侧草坡、sleeping_bag1 西侧 150.0；粉色草坪火烈鸟，插地杆完整可见",
        },
        {
            "map": "wheat_c1",
            "target": "wheat_detail_outhouse",
            "model": "models/props_urban/outhouse002.mdl",
            "origin": "1940 2660 519.8",
            "yaw": 90,
            "classname": "prop_dynamic_override",
            "note": "白谷仓西侧、gas_pump 东侧 150.0；绿色移动旱厕，实拍落地、比例正常",
        },
    ],
    "bsp_deltas": [
        {"map": x["map"], "before": x["bsp_before"], "after": x["bsp_after"],
         "delta": x["bsp_after"] - x["bsp_before"], "added": x["added"]}
        for x in install
    ],
    "total_bsp_delta_round17": sum(x["bsp_after"] - x["bsp_before"] for x in install),
    "total_bsp_after_round17": v["total_bsp_bytes"],
    "screenshots": [
        "reports/walk_run/round17_c3_a.png",
        "reports/walk_run/round17_c1_bench_a.png",
        "reports/walk_run/round17_c1_bench_b.png",
        "reports/walk_run/round17_i1_flamingo_a.png",
        "reports/walk_run/round17_i1_flamingo_b.png",
        "reports/walk_run/round17_wheat_outhouse_a.png",
        "reports/walk_run/round17_wheat_outhouse_b.png",
        "reports/walk_run/round17_details_contact_20261123.jpg",
    ],
    "discarded": [
        "reports/walk_run/round17_m1_a.png",
        "reports/walk_run/round17_m1_a_crop.png",
    ],
    "note": "metro_c1 长椅在站台边缘悬空，已回滚该图并改用 c1 广场长椅；c1/c3/i1/wheat 四图各变 lump 0，其余 lump 与 PVS 不变。",
    "vpk": {
        "bytes": 51915333,
        "sha256": "412F7DB7D984232E5650ABAC389C49B7BE09B92F22D8F2DC1F4A8901CE6D0EA2",
        "note": "海岛 i1 火烈鸟进 VPK；工作区/addons/pack 三包同哈希",
    },
    "status": "4/4 smoke PASS；14 flags 全 true",
}

# 历史索引补第十七批
d.setdefault("historical", {})["round17"] = "4 图各补 1 件：c3 喷泉、c1 长椅、i1 火烈鸟、wheat 旱厕；metro 长椅因悬空回滚"
d["historical"]["round17_json"] = "reports/all_maps_detail_round17_install_20261123.json"

# FPS 覆盖说明补上第十七批
if "regression" in d:
    d["regression"]["fps_note"] = (
        "FPS 回归只覆盖前四批 20 个实体；第五/第六/第七批共 36 个小件、第八批 9 个、"
        "第九批 7 个、第十批 3 个、第十一批 3 个、第十二批 4 个、第十三批 4 个、"
        "第十四批 4 个、第十五批 4 个、第十六批 4 个、第十七批 4 个都没有重跑 FPS。"
    )

FINAL.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("[WRITE]", FINAL)
print("rounds", d["rounds"], "props", d["total_added_props"], "bsp", d["total_bsp_size_final"],
      "delta", d["total_bsp_delta"], "pct", d["total_bsp_delta_percent"])
