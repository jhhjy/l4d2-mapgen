# -*- coding: utf-8 -*-
"""盘点 metro_c2 机位附近所有实体/世界 solids 的大垂直面材质。"""
from pathlib import Path
from srctools import vmf

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c2.vmf")
v = vmf.VMF.parse(p)

solids = [("world", s) for s in v.brushes]
for ent in v.entities:
    for s in ent.solids:
        solids.append((ent["classname"], s))

for owner, s in solids:
    mn, mx = s.get_bbox()
    size = (mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
    if size[2] < 100 or max(size[0], size[1]) < 300:
        continue
    if not (mn.x < -1800 and mx.x > -3500 and mn.z < -400 and mx.z > -800):
        continue
    vert = []
    for side in s.sides:
        n = side.normal()
        if abs(n.z) < 0.5:
            vert.append(side.mat)
    if vert:
        print(f"{owner:14s} id={s.id} size={tuple(round(q,1) for q in size)} bbox={tuple(round(q,1) for q in mn)}~{tuple(round(q,1) for q in mx)} vert_mats={sorted(set(vert))}")
