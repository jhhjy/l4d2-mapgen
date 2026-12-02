# -*- coding: utf-8 -*-
"""列出 metro_c2 机位附近 900 单位内的模型。"""
from pathlib import Path
from srctools import vmf, Vec

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c2.vmf")
v = vmf.VMF.parse(p)
cam = Vec(-3100, 330, -610)
for e in v.entities:
    if e["classname"] not in ("prop_static", "prop_dynamic", "prop_physics"):
        continue
    o = e.get("origin")
    if not o:
        continue
    try:
        p0 = Vec.from_str(o)
    except Exception:
        continue
    d = (p0 - cam)
    dist = (d.x ** 2 + d.y ** 2 + d.z ** 2) ** 0.5
    if dist < 900:
        print(f"d={dist:7.1f} {e['classname']:12s} {e.get('model')} origin={o} angles={e.get('angles')} scale={e.get('uniformscale')}")
