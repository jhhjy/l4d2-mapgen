# -*- coding: utf-8 -*-
"""R233 只读：检查积水候选点周边实体与静态道具，避免压到围栏/石块。"""
from __future__ import annotations
import math
from pathlib import Path
from srctools.bsp import BSP
from srctools import Vec
ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
bsp = BSP(str(ROOT / "maps" / "campaign" / "wheat_c2.bsp"))
CAND = [
    ("large", Vec(6300, 6065, 521.1), 100),
    ("medium", Vec(6270, 6120, 521.1), 70),
    ("small", Vec(6210, 6080, 521.05), 40),
    ("small2", Vec(6340, 6030, 521.05), 40),
]
props = [(str(p.model).split("#")[0], Vec(p.origin)) for p in bsp.props]
ents = []
for e in bsp.ents.entities:
    if "origin" in e:
        try:
            ents.append((e.get("classname",""), e.get("targetname",""), Vec(e["origin"])))
        except Exception:
            pass
for name, p, rad in CAND:
    print(f"--- {name} {p} rad={rad}")
    near = []
    for m, o in props:
        d = (o - p).len()
        if d <= rad:
            near.append((round(d,1), "PROP", m, tuple(round(v,1) for v in o)))
    for c, t, o in ents:
        d = (o - p).len()
        if d <= rad:
            near.append((round(d,1), c, t, tuple(round(v,1) for v in o)))
    for row in sorted(near)[:12]:
        print(row)

