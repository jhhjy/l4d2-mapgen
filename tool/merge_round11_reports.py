# -*- coding: utf-8 -*-
"""合并第十一批 i1（冰桶终版）与 i2/i3 的安装/复核记录，保证最终文件只保留有效行。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "reports"

install_i1 = json.loads((REP / "all_maps_detail_round11_install_i1_20261123.json").read_text(encoding="utf-8"))
install_all = json.loads((REP / "all_maps_detail_round11_install_20261123.json").read_text(encoding="utf-8"))
merged_install = [install_i1[0]] + [row for row in install_all if row["map"] != "island_c1"]
(REP / "all_maps_detail_round11_install_20261123.json").write_text(
    json.dumps(merged_install, ensure_ascii=False, indent=2), encoding="utf-8")

points_i1 = json.loads((REP / "all_maps_detail_round11_points_20261123.json").read_text(encoding="utf-8"))
points_i23 = json.loads((REP / "all_maps_detail_round11_points_i23_20261123.json").read_text(encoding="utf-8"))
merged_points = points_i1["points"] + points_i23["points"]
(REP / "all_maps_detail_round11_points_20261123.json").write_text(
    json.dumps({"points": merged_points, "all_ok": all(p["ok"] for p in merged_points)}, ensure_ascii=False, indent=2),
    encoding="utf-8")

print("[install]", [(r["map"], r["added"][0], r["bsp_after"]) for r in merged_install])
print("[points]", [(p["map"], p["target"], p["ok"]) for p in merged_points])
print("[points all_ok]", all(p["ok"] for p in merged_points))
