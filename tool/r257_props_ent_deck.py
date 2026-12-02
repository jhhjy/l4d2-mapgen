# -*- coding: utf-8 -*-
"""列出 deck 附近的 prop_dynamic / prop_dynamic_override 实体。"""
from srctools.bsp import BSP

P = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\_r257_worlddeck_probe.bsp"
b = BSP(P)
n = 0
for ent in b.ents.entities:
    cls = str(ent.get("classname", ""))
    if cls not in ("prop_dynamic", "prop_dynamic_override"):
        continue
    o = str(ent.get("origin", "0 0 0")).split()
    try:
        x, y, z = map(float, o)
    except Exception:
        continue
    if -3200 <= x <= -2990 and -380 <= y <= -180 and 360 <= z <= 500:
        n += 1
        print(f"ENT cls={cls} model={ent.get('model','')} target={ent.get('targetname','')} origin={x:.1f},{y:.1f},{z:.1f} solid={ent.get('solid','')} modelscale={ent.get('modelscale','1')}")
print("COUNT", n)

