# -*- coding: utf-8 -*-
"""把第十七批安装记录合并成最终 4 图版本：c3 喷泉 + c1 长椅 + i1 火烈鸟 + wheat 旱厕。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
old_path = ROOT / "reports" / "all_maps_detail_round17_install_20261123.json"
c1_path = ROOT / "reports" / "all_maps_detail_round17_install_c1_20261123.json"
out_path = ROOT / "reports" / "all_maps_detail_round17_install_20261123.json"

old = json.loads(old_path.read_text(encoding="utf-8"))
c1 = json.loads(c1_path.read_text(encoding="utf-8"))
# 保留 c3/i1/wheat，去掉已回滚的 metro，再补 c1。
merged = [x for x in old if x["map"] != "metro_c1"] + [x for x in c1 if x["map"] == "skyscraper_c1"]
order = ["skyscraper_c3", "skyscraper_c1", "island_c1", "wheat_c1"]
merged.sort(key=lambda x: order.index(x["map"]))
total = sum(x["bsp_after"] - x["bsp_before"] for x in merged)
out_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[WRITE] {out_path}")
for x in merged:
    print(x["map"], x["bsp_before"], "->", x["bsp_after"], "+", x["bsp_after"] - x["bsp_before"], x["added"])
print("total_delta", total)
