# -*- coding: utf-8 -*-
"""定位海岛 c1 出生点附近高处的草/植被实体，只读。"""
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
bsp = BSP(ROOT / "maps" / "campaign" / "island_c1.bsp")

starts = []
for ent in bsp.ents.entities:
    if str(ent.get("classname", "")) == "info_player_start":
        starts.append(tuple(map(float, str(ent["origin"]).split())))
print("START", starts)

print("\nENTITIES within 600, z > spawn+70:")
for ent in bsp.ents.entities:
    if str(ent.get("classname", "")) == "info_player_start":
        continue
    try:
        x, y, z = map(float, str(ent.get("origin", "")).split())
    except Exception:
        continue
    for sx, sy, sz in starts:
        d = ((x - sx) ** 2 + (y - sy) ** 2) ** 0.5
        if d < 600 and z > sz + 70:
            print(f"{ent.get('classname')} tn={ent.get('targetname')} "
                  f"model={ent.get('model')} origin={ent.get('origin')} "
                  f"d={d:.0f} dz={z - sz:.0f}")

print("\nSTATIC PROPS within 600, z > spawn+70:")
for i, pr in enumerate(bsp.props):
    for sx, sy, sz in starts:
        d = ((pr.origin.x - sx) ** 2 + (pr.origin.y - sy) ** 2) ** 0.5
        if d < 600 and pr.origin.z > sz + 70:
            print(i, pr.model, pr.origin, f"d={d:.0f} dz={pr.origin.z - sz:.0f}")
