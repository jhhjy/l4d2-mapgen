# -*- coding: utf-8 -*-
"""列出城市图里大块地面 brush，供替换广场铺装材质。"""
from pathlib import Path
from srctools import vmf

for name in ("skyscraper_c1", "skyscraper_c3"):
    p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign") / (name + ".vmf")
    v = vmf.VMF.parse(p)
    print("==", name, "brushes", len(v.brushes))
    for s in v.brushes:
        mn, mx = s.get_bbox()
        size = (mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
        if size[0] > 800 and size[1] > 800 and 350 < mx.z < 520:
            mats = {side.mat for side in s.sides}
            print(" id", s.id, "min", tuple(round(x, 1) for x in mn), "max", tuple(round(x, 1) for x in mx), "mats", sorted(mats)[:5])
