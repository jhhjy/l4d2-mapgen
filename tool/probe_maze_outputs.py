# -*- coding: utf-8 -*-
"""打印迷宫 BSP 中 hint/exit 实体的输出，用于修复 VMF 坏 output。"""
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
bsp = BSP(ROOT / "maps" / "maze_alone.bsp")
for ent in bsp.ents.entities:
    tn = str(ent.get("targetname", ""))
    if not (tn.startswith("maze_hint") or tn.startswith("maze_exit")):
        continue
    print("ENTITY", ent.get("classname"), tn)
    for out in getattr(ent, "outputs", []):
        print(" ", out.output, "->", out.target, out.input, repr(out.params), out.delay, out.times)
