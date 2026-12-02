# -*- coding: utf-8 -*-
"""R233 只读：计算 3 个积水点中心/四角/边缘地面高度。"""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
from r92_island_c3_groundfix import floor_at
from srctools.bsp import BSP
ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
bsp = BSP(str(ROOT / "maps" / "campaign" / "wheat_c2.bsp"))
CAND = [
    ("large", 6320, 6070, 96),
    ("medium", 6200, 6130, 64),
    ("small", 6400, 6155, 32),
]
for name, x, y, r in CAND:
    pts = [(x,y),(x+r,y),(x-r,y),(x,y+r),(x,y-r),(x+r*0.7,y+r*0.7),(x-r*0.7,y+r*0.7),(x+r*0.7,y-r*0.7),(x-r*0.7,y-r*0.7)]
    hs = []
    for px, py in pts:
        h = floor_at(bsp, px, py, 700, 450)
        hs.append((px,py, None if not h else (round(h[0],3), h[1])))
    print("---", name, "r", r)
    for row in hs:
        print(row)
    zs = [h[2][0] for h in hs if h[2]]
    print("RANGE", min(zs), max(zs), "RELIEF", round(max(zs)-min(zs),3))

