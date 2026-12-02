# -*- coding: utf-8 -*-
"""列出 deck 附近的静态道具。"""
from srctools.bsp import BSP

P = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\_r257_worlddeck_probe.bsp"
b = BSP(P)
for p in list(b.static_props()):
    o = p.origin
    if -3200 <= o.x <= -2990 and -380 <= o.y <= -180 and 360 <= o.z <= 500:
        print(f"PROP model={p.model} origin={o.x:.1f},{o.y:.1f},{o.z:.1f} solidity={p.solidity} scaling={p.scaling} angles={p.angles}")
