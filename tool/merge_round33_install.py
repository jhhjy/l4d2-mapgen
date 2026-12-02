# -*- coding: utf-8 -*-
"""合并第三十三批最终安装记录：保留 m2/maze/i2，去掉废弃的 m3，加入 i3。

v1 记录保留为 .v1，方便复盘 m3 矮桌尝试。
"""
from __future__ import annotations

import json
from pathlib import Path

R = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
v1 = json.loads((R / "all_maps_detail_round33_install_20261123.json.v1").read_text(encoding="utf-8"))
i3 = json.loads((R / "all_maps_detail_round33_install_i3_20261123.json").read_text(encoding="utf-8"))
keep = {item["map"]: item for item in v1 if item["map"] != "metro_c3"}
for item in i3:
    keep[item["map"]] = item
order = ["metro_c2", "maze_alone", "island_c2", "island_c3"]
final = [keep[m] for m in order]
out = R / "all_maps_detail_round33_install_20261123.json"
out.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[WRITE] {out} maps={len(final)}")
for item in final:
    print(f"{item['map']:12s} {item['bsp_before']:,}->{item['bsp_after']:,} delta={item['bsp_after']-item['bsp_before']:+,} pvs_same={item['pvs_same']}")
