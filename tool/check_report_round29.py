# -*- coding: utf-8 -*-
"""校验第二十九批报告与总表关键数字是否一致。"""

import json
from pathlib import Path

REPORT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\11图细节优化_20261122.md")
FINAL = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\all_maps_details_final_20261122.json")
VERIFY = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\all_maps_detail_round29_verify_20261123.json")

text = REPORT.read_text(encoding="utf-8")
final = json.loads(FINAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

# 只截取“当前 11 图终态”小节，避免把后面的历史明细表一起算进去。
start = text.index("## 当前 11 图终态")
end = text.index("## 第一轮逐图明细", start)
section = text[start:end]

rows = []
for line in section.splitlines():
    if line.startswith("| skyscraper_") or line.startswith("| metro_") or line.startswith("| maze_") or line.startswith("| island_") or line.startswith("| wheat_"):
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) >= 5 and cells[2].replace(",", "").isdigit():
            rows.append((cells[0], int(cells[2].replace(",", ""))))

expected_maps = 11
if len(rows) != expected_maps:
    raise SystemExit(f"终态表地图行数 {len(rows)}，预期 {expected_maps}")

sum_bsp = sum(v for _, v in rows)
if sum_bsp != final["total_bsp_size_final"]:
    raise SystemExit(f"终态表 BSP 合计 {sum_bsp:,}，总表 {final['total_bsp_size_final']:,}")

if final["rounds"] != 29 or final["total_added_props"] != 150:
    raise SystemExit("总表 rounds/total_added_props 不是 29/150")

if verify["flags"].get("smoke_4_of_4") is not True or len(verify["flags"]) != 14:
    raise SystemExit("第二十九批 verify flags 不是 14 项全 true")

checks = {
    "标题为二十九轮": "（二十九轮，2026-11-23 终态）" in text,
    "终态表 11 图 BSP 合计": sum_bsp,
    "总表 rounds": final["rounds"],
    "总表实体数": final["total_added_props"],
    "总表 BSP": final["total_bsp_size_final"],
    "总表 PVS": final["total_pvs_bytes"],
    "第二十九批 flags": len(verify["flags"]),
    "smoke": f"{verify['smoke']['pass']}/{verify['smoke']['total']}",
}
for k, v in checks.items():
    print(f"{k}: {v}")
