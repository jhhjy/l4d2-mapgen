# -*- coding: utf-8 -*-
"""列出 c3 机位附近所有大 brush（不限朝向）。"""
from pathlib import Path
from srctools import vmf

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c3.vmf")
v = vmf.VMF.parse(p)
for br in v.brushes:
    mn, mx = br.get_bbox()
    sx, sy, sz = mx.x - mn.x, mx.y - mn.y, mx.z - mn.z
    if max(sx, sy) < 400 or sz < 100:
        continue
    if not (mn.x < -1800 and mx.x > -3500 and mn.y < 800 and mx.y > -1000):
        continue
    print(f"id={br.id} bbox=({mn.x:.1f},{mn.y:.1f},{mn.z:.1f})~({mx.x:.1f},{mx.y:.1f},{mx.z:.1f}) size=({sx:.1f},{sy:.1f},{sz:.1f}) mats={sorted({s.mat for s in br.sides})}")
