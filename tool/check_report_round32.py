# -*- coding: utf-8 -*-
"""校验第三十二批报告、总表与 verify JSON 的关键数字是否一致。"""

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORT = ROOT / "reports" / "11图细节优化_20261122.md"
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round32_verify_20261123.json"

text = REPORT.read_text(encoding="utf-8")
final = json.loads(FINAL.read_text(encoding="utf-8"))
verify = json.loads(VERIFY.read_text(encoding="utf-8"))

# 只截取“当前 11 图终态”小节，避免把后面的历史明细表一起算进去。
start = text.index("## 当前 11 图终态")
end = text.index("## 第一轮逐图明细", start)
section = text[start:end]

rows = []
for line in section.splitlines():
    if line.startswith(("| skyscraper_", "| metro_", "| maze_", "| island_", "| wheat_")):
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) >= 5 and cells[2].replace(",", "").isdigit():
            rows.append((cells[0], int(cells[2].replace(",", ""))))

if len(rows) != 11:
    raise SystemExit(f"终态表地图行数 {len(rows)}，预期 11")

sum_bsp = sum(v for _, v in rows)
if sum_bsp != final["total_bsp_size_final"]:
    raise SystemExit(f"终态表 BSP 合计 {sum_bsp:,}，总表 {final['total_bsp_size_final']:,}")

verify_sum = sum(x["bsp_bytes"] for x in verify["map_totals"])
if verify_sum != final["total_bsp_size_final"]:
    raise SystemExit(f"verify 地图合计 {verify_sum:,}，总表 {final['total_bsp_size_final']:,}")

if final["rounds"] != 32 or final["total_added_props"] != 162:
    raise SystemExit("总表 rounds/total_added_props 不是 32/162")

if len(verify["flags"]) != 16 or not all(verify["flags"].values()):
    raise SystemExit("第三十二批 verify flags 不是 16 项全 true")

if verify["smoke"]["pass"] != 4 or verify["smoke"]["total"] != 4:
    raise SystemExit("第三十二批 smoke 不是 4/4")

checks = {
    "标题为三十二轮": "（三十二轮，2026-11-23 终态）" in text,
    "第三十二批正文": "## 第三十二批：城市日常四件（4 图 4 件）" in text,
    "终态表 11 图 BSP 合计": f"{sum_bsp:,}",
    "总表 rounds": final["rounds"],
    "总表实体数": final["total_added_props"],
    "总表 BSP": f"{final['total_bsp_size_final']:,}",
    "总表 PVS": f"{final['total_pvs_bytes']:,}",
    "verify flags": len(verify["flags"]),
    "smoke": f"{verify['smoke']['pass']}/{verify['smoke']['total']}",
}
for k, v in checks.items():
    print(f"{k}: {v}")
