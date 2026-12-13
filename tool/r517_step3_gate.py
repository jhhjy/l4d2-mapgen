# -*- coding: utf-8 -*-
"""裁定29 第3步：完整 navgen 两条硬验收，逐档逐遍判定。
门：① SPAWN_CHECKPOINT 覆盖区数占比 0.1%–5%（0.001–0.05）；② 必须有 SPAWN_NO_MOBS 位。
缺一即判该图 navgen 未完成。读取 reports/navgen_navmaxview_<档>_pass<N>.json，
把 checkpoint 区数/占比与 NO_MOBS 是否到位落进 reports/r517_step3_gate.json。
注意：SPAWN_* 位在 spawn_attr 字段；generic attr 的 0x2000 是 NAV_MESH_NO_MERGE，不是 NO_MOBS。
"""
import json, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(BASE, "reports")

# 硬门阈值（照抄裁定29，不改）
CK_MIN, CK_MAX = 0.001, 0.05  # CHECKPOINT 占比 0.1%–5%

records = []
for v in (6000, 4000, 2000):
    for p in (1, 2):
        fp = os.path.join(REP, "navgen_navmaxview_{0}_pass{1}.json".format(v, p))
        r = json.load(open(fp, encoding="utf-8"))
        ck_ok = (r["checkpoint_areas"] > 0) and (CK_MIN <= r["checkpoint_ratio"] <= CK_MAX)
        nm_ok = bool(r["has_no_mobs"])
        passed = ck_ok and nm_ok
        records.append({
            "view_distance": v,
            "pass": p,
            "areas": r["areas"],
            "checkpoint_areas": r["checkpoint_areas"],
            "checkpoint_ratio": r["checkpoint_ratio"],
            "checkpoint_gate": ck_ok,
            "has_no_mobs": r["has_no_mobs"],
            "no_mobs_gate": nm_ok,
            "gate_pass": passed,
        })

out = {
    "map": "r517_takeover_a",
    "seed": 701,
    "thresholds": {"checkpoint_ratio_min": CK_MIN, "checkpoint_ratio_max": CK_MAX,
                    "require_no_mobs": True},
    "records": records,
    "all_pass": all(x["gate_pass"] for x in records),
    "note": "本探针六遍均 checkpoint=0 / no_mobs=false，硬门未过；根因交第4步实体核对。",
}
p = os.path.join(REP, "r517_step3_gate.json")
json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
for x in records:
    print("view={0} p{1} ck={2}({3:.4f}%) no_mobs={4} -> {5}".format(
        x["view_distance"], x["pass"], x["checkpoint_areas"],
        x["checkpoint_ratio"] * 100, x["has_no_mobs"],
        "PASS" if x["gate_pass"] else "FAIL"))
print("written", p)
