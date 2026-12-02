# -*- coding: utf-8 -*-
"""列出机位正上方所有 brush/实体 solids，定位真正的天花板。"""
from pathlib import Path
from srctools import vmf

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c2.vmf")
CAM = (-3100.0, 330.0, -610.0)

v = vmf.VMF.parse(VMF)
solids = [("world", s) for s in v.brushes]
for ent in v.entities:
    for s in ent.solids:
        solids.append((ent["classname"], s))

for owner, br in solids:
    mn, mx = br.get_bbox()
    if mn.x <= CAM[0] <= mx.x and mn.y <= CAM[1] <= mx.y and mx.z > CAM[2]:
        mats = sorted({s.mat for s in br.sides})
        print(f"{owner:18s} id={br.id} bbox=({mn.x:.1f},{mn.y:.1f},{mn.z:.1f})~({mx.x:.1f},{mx.y:.1f},{mx.z:.1f}) size=({mx.x-mn.x:.1f},{mx.y-mn.y:.1f},{mx.z-mn.z:.1f}) mats={mats}")
