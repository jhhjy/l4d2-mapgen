# -*- coding: utf-8 -*-
"""列出 metro_c3 机位左侧白色列车/墙体的大垂直面。"""
from pathlib import Path
from srctools import vmf

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c3.vmf")
v = vmf.VMF.parse(p)
for br in v.brushes:
    mn, mx = br.get_bbox()
    sx, sy, sz = mx.x - mn.x, mx.y - mn.y, mx.z - mn.z
    if sx < 500 or sz < 200:
        continue
    if not (mn.x < -1800 and mx.x > -3500 and mn.y < 500 and mx.y > -800):
        continue
    vert = []
    for s in br.sides:
        n = s.normal()
        if abs(n.z) < 0.5 and abs(n.y) > 0.5:
            vert.append((s.mat, round(n.y, 2)))
    if vert:
        print(f"id={br.id} bbox=({mn.x:.1f},{mn.y:.1f},{mn.z:.1f})~({mx.x:.1f},{mx.y:.1f},{mx.z:.1f}) size=({sx:.1f},{sy:.1f},{sz:.1f}) vert={sorted(set(vert))}")
