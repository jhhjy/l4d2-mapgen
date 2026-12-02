# -*- coding: utf-8 -*-
"""统计 11 张地图 VMF 中 targetname 含 detail 的实体块数量，用于累计件数校验。"""
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FILES = [
    ROOT / "maps/campaign/skyscraper_c1.vmf",
    ROOT / "maps/campaign/skyscraper_c2.vmf",
    ROOT / "maps/campaign/skyscraper_c3.vmf",
    ROOT / "maps/campaign/metro_c1.vmf",
    ROOT / "maps/campaign/metro_c2.vmf",
    ROOT / "maps/campaign/metro_c3.vmf",
    ROOT / "maps/maze_alone.vmf",
    ROOT / "maps/campaign/island_c1.vmf",
    ROOT / "maps/campaign/island_c2.vmf",
    ROOT / "maps/campaign/island_c3.vmf",
    ROOT.parent / "maps/campaign/wheat_c1.vmf",
]

total = 0
for path in FILES:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    count = len(re.findall(r'"targetname"\s+"[^"]*detail[^"]*"', text, re.I))
    total += count
    print(f"{path.name}: {count}")
print(f"TOTAL: {total}")
