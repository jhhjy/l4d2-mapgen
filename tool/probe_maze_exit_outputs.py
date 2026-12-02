# -*- coding: utf-8 -*-
"""打印迷宫 BSP 所有指向 maze_exit_cmd 的输出。"""
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
for name in ("maze_alone", "maze_c2", "maze_c3"):
    bsp = BSP(ROOT / "maps" / f"{name}.bsp")
    print("====", name)
    for ent in bsp.ents.entities:
        for out in getattr(ent, "outputs", []):
            if out.target == "maze_exit_cmd" or out.target.startswith("maze_hint"):
                print(f"{ent.get('classname')} tn={ent.get('targetname')} | {out.output} -> {out.target} {out.input} {out.params!r} {out.delay} {out.times}")
