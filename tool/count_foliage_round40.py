# -*- coding: utf-8 -*-
"""统计 11 图当前 foliage 模型数量与种类，供第40轮报告用。"""
from pathlib import Path
import re, collections

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OTHER = Path(r"C:\Users\<user>\Documents\agent-workspace")
MAPS = [
    ("skyscraper_c1", WS / "maps/campaign/skyscraper_c1.vmf"),
    ("skyscraper_c2", WS / "maps/campaign/skyscraper_c2.vmf"),
    ("skyscraper_c3", WS / "maps/campaign/skyscraper_c3.vmf"),
    ("metro_c1", WS / "maps/campaign/metro_c1.vmf"),
    ("metro_c2", WS / "maps/campaign/metro_c2.vmf"),
    ("metro_c3", WS / "maps/campaign/metro_c3.vmf"),
    ("maze_alone", WS / "maps/maze_alone.vmf"),
    ("island_c1", WS / "maps/campaign/island_c1.vmf"),
    ("island_c2", WS / "maps/campaign/island_c2.vmf"),
    ("island_c3", WS / "maps/campaign/island_c3.vmf"),
    ("wheat_c1", OTHER / "maps/campaign/wheat_c1.vmf"),
]
for name, path in MAPS:
    text = path.read_text(encoding="utf-8", errors="ignore")
    models = re.findall(r'"model"\s+"([^"]*foliage[^"]*)"', text)
    counts = collections.Counter(models)
    print(f"{name}\t{len(models)}\t{len(counts)}")
    for m, c in counts.most_common():
        print(f"  {c:3d}  {m}")
