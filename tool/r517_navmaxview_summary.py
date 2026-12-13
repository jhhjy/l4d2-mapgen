# -*- coding: utf-8 -*-
"""裁定29 第2步：汇总六遍 navmaxview 结果，落合并 JSON + 按判据给结论。
只读取 reports 下 navgen_navmaxview_<档>_pass<N>.json，不重新生成。"""
import json, os, statistics

# reports 目录（本脚本在 tool\ 下，上一级即 default-workspace）
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(BASE, "reports")

rows = []
for v in (6000, 4000, 2000):
    for p in (1, 2):
        fp = os.path.join(REP, "navgen_navmaxview_{0}_pass{1}.json".format(v, p))
        rows.append(json.load(open(fp, encoding="utf-8")))

summary = {}
for v in (6000, 4000, 2000):
    rs = [r for r in rows if r["view_distance"] == v]
    summary[str(v)] = {
        "nav_bytes_mean": round(statistics.mean(r["nav_bytes"] for r in rs)),
        "nav_bytes": [r["nav_bytes"] for r in rs],
        "areas": rs[0]["areas"],
        "main_component": rs[0]["main_component"],
        "main_ratio": rs[0]["main_ratio"],
        "gen_elapsed_s_mean": round(statistics.mean(r["gen_elapsed_s"] for r in rs), 1),
        "gen_elapsed_s": [r["gen_elapsed_s"] for r in rs],
        "checkpoint_areas": rs[0]["checkpoint_areas"],
        "has_no_mobs": rs[0]["has_no_mobs"],
    }

m6000 = summary["6000"]["main_component"]
m2000 = summary["2000"]["main_component"]
# 判据（照抄裁定29）：2000档体积显著下降且主连通变化<1点→采纳；连通>2点→放弃
vol_drop = (summary["6000"]["nav_bytes_mean"] - summary["2000"]["nav_bytes_mean"]) / summary["6000"]["nav_bytes_mean"] * 100
main_chg = m2000 - m6000
adopt = (summary["2000"]["nav_bytes_mean"] < summary["6000"]["nav_bytes_mean"] * 0.9) and abs(main_chg) < 1
verdict = {
    "volume_drop_2000_vs_6000_pct": round(vol_drop, 2),
    "main_component_change_points": main_chg,
    "main_ratio_change": round(summary["2000"]["main_ratio"] - summary["6000"]["main_ratio"], 6),
    "areas_change": summary["2000"]["areas"] - summary["6000"]["areas"],
    "rule": "2000档体积显著下降且主连通变化<1点→采纳；连通变化>2点→判影响拓扑、放弃",
    "decision": "ADOPT_2000" if adopt else "REJECT",
}
out = {"map": "r517_takeover_a", "seed": 701, "trials": summary, "verdict": verdict}
p = os.path.join(REP, "r517_navmaxview_result.json")
json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(verdict, ensure_ascii=False, indent=2))
print("written", p)
