# -*- coding: utf-8 -*-
"""列出海岛 c1 出生点周围 350 单位内所有带模型的实体/静态道具。"""
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
bsp = BSP(ROOT / "maps" / "campaign" / "island_c1.bsp")
starts = [tuple(map(float, str(e["origin"]).split()))
          for e in bsp.ents.entities
          if str(e.get("classname", "")) == "info_player_start"]
sx, sy, sz = starts[0]
print("START", starts)

print("\nENTITIES within 350 (model/class):")
for ent in bsp.ents.entities:
    try:
        x, y, z = map(float, str(ent.get("origin", "")).split())
    except Exception:
        continue
    d = ((x - sx) ** 2 + (y - sy) ** 2) ** 0.5
    if d < 350 and (ent.get("model") or "weed" in str(ent.get("targetname", ""))):
        print(f"{ent.get('classname')} tn={ent.get('targetname')} "
              f"model={ent.get('model')} origin={ent.get('origin')} d={d:.0f} dz={z - sz:.0f}")

print("\nSTATIC PROPS within 350:")
for i, pr in enumerate(bsp.props):
    d = ((pr.origin.x - sx) ** 2 + (pr.origin.y - sy) ** 2) ** 0.5
    if d < 350:
        print(i, pr.model, pr.origin, f"d={d:.0f} dz={pr.origin.z - sz:.0f}")
