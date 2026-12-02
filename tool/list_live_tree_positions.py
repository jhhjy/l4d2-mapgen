# -*- coding: utf-8 -*-
"""列出城市/海岛/农场里适合近景的活树实体（替换来的大乔木）。"""
from pathlib import Path
import re

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OTHER = Path(r"C:\Users\<user>\Documents\agent-workspace")
MAPS = [("skyscraper_c1", WS/"maps/campaign/skyscraper_c1.vmf"), ("island_c1", WS/"maps/campaign/island_c1.vmf"), ("wheat_c1", OTHER/"maps/campaign/wheat_c1.vmf")]
TREE = r"urban_tree_giant01_medium|urban_tree_giant02_medium|urban_tree01_medium|urban_streettree01_medium|urban_trees_cluster02|urban_palm01_medium|tree_city01"

for name, path in MAPS:
    text = path.read_text(encoding="utf-8", errors="ignore")
    ents = re.findall(r"entity\s*\{[\s\S]*?\n\}", text)
    print("\n==", name)
    for e in ents:
        m = re.search(r'"model"\s+"models/props_foliage/(' + TREE + r')\.mdl"', e)
        if not m:
            continue
        o = re.search(r'"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"', e)
        s = re.search(r'"uniformscale"\s+"([^"]+)"', e)
        print(f"  {m.group(1):28s} {o.group(1) if o else '?':>10} {o.group(2) if o else '?':>10} {o.group(3) if o else '?':>10} scale={s.group(1) if s else '-'}")
