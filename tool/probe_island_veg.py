# -*- coding: utf-8 -*-
"""列出海岛 c1 出生点 1000 单位内所有植被模型，含静态道具与实体。"""
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
bsp = BSP(ROOT / "maps" / "campaign" / "island_c1.bsp")
starts = [tuple(map(float, str(e["origin"]).split()))
          for e in bsp.ents.entities
          if str(e.get("classname", "")) == "info_player_start"]
sx, sy, sz = starts[0]

print("ENTITIES vegetation within 1000:")
for ent in bsp.ents.entities:
    model = str(ent.get("model", ""))
    if not any(k in model.lower() for k in ("weed", "bush", "fern", "grass", "plant", "tree", "palm")):
        continue
    try:
        x, y, z = map(float, str(ent.get("origin", "")).split())
    except Exception:
        continue
    d = ((x - sx) ** 2 + (y - sy) ** 2) ** 0.5
    if d < 1000:
        print(f"{ent.get('classname')} tn={ent.get('targetname')} "
              f"model={model} origin={ent.get('origin')} d={d:.0f} dz={z - sz:.0f}")

print("\nSTATIC PROPS vegetation within 1000:")
for i, pr in enumerate(bsp.props):
    if not any(k in pr.model.lower() for k in ("weed", "bush", "fern", "grass", "plant", "tree", "palm")):
        continue
    d = ((pr.origin.x - sx) ** 2 + (pr.origin.y - sy) ** 2) ** 0.5
    if d < 1000:
        print(i, pr.model, pr.origin, f"d={d:.0f} dz={pr.origin.z - sz:.0f}")
