# -*- coding: utf-8 -*-
"""列出各 metro VMF 中可能是顶棚的大块混凝土 brush。"""
import sys
from pathlib import Path
from srctools import vmf

for name in sys.argv[1:]:
    p = Path(name)
    v = vmf.VMF.parse(p)
    print(f"\n== {p.name}")
    for br in v.brushes:
        mn, mx = br.get_bbox()
        sx, sy, sz = mx.x - mn.x, mx.y - mn.y, mx.z - mn.z
        mats = {s.mat for s in br.sides}
        if "concrete/concrete_floor_01" not in mats:
            continue
        if sx < 500 or sy < 300 or sz < 100:
            continue
        print(f"id={br.id} bbox=({mn.x:.1f},{mn.y:.1f},{mn.z:.1f})~({mx.x:.1f},{mx.y:.1f},{mx.z:.1f}) size=({sx:.1f},{sy:.1f},{sz:.1f})")
