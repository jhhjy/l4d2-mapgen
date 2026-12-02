# -*- coding: utf-8 -*-
"""列出地铁机位附近的大 brush，定位挡住视线的巨型斜面。"""
from pathlib import Path
from srctools import vmf

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c2.vmf")
v = vmf.VMF.parse(p)
for s in v.brushes:
    mn, mx = s.get_bbox()
    size = (mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
    if max(size) < 400:
        continue
    if not (mn.x < -2000 and mx.x > -3600 and mn.y < 800 and mx.y > -300):
        continue
    sloped = []
    for side in s.sides:
        n = side.normal()
        if (abs(n.x) > 0.01 and abs(n.y) > 0.01) or (abs(n.x) > 0.01 and abs(n.z) > 0.01) or (abs(n.y) > 0.01 and abs(n.z) > 0.01):
            sloped.append((round(n.x, 2), round(n.y, 2), round(n.z, 2), side.mat))
    if sloped:
        print("id", s.id, "min", tuple(round(x, 1) for x in mn), "max", tuple(round(x, 1) for x in mx), "size", tuple(round(x, 1) for x in size))
        print("  sloped", sloped[:6])
