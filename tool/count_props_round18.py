# -*- coding: utf-8 -*-
"""统计各图全部 prop 实体数量，用于第十八批密度体检。"""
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
for p in FILES:
    t = p.read_text(encoding="utf-8", errors="replace")
    print(f"{p.name}: props={len(re.findall(chr(34) + 'classname' + chr(34) + chr(32) + chr(34) + 'prop_', t))}")
