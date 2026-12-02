# -*- coding: utf-8 -*-
"""沿相机 +X 射线找出第一个挡视线的 brush。"""
from pathlib import Path
from srctools import vmf

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c2.vmf")
v = vmf.VMF.parse(p)
cam = (-3100.0, 330.0, -610.0)
hits = []
for s in v.brushes:
    mn, mx = s.get_bbox()
    if not (mn.y <= cam[1] <= mx.y and mn.z <= cam[2] <= mx.z):
        continue
    if mx.x <= cam[0]:
        continue
    # 只保留从相机前方开始、距离最近的
    hits.append((mn.x, s))
hits.sort(key=lambda t: t[0])
for x, s in hits[:10]:
    mn, mx = s.get_bbox()
    mats = sorted({side.mat for side in s.sides})
    print(f"x0={x:8.1f} bbox=({mn.x:.1f},{mn.y:.1f},{mn.z:.1f})~({mx.x:.1f},{mx.y:.1f},{mx.z:.1f}) mats={mats}")
