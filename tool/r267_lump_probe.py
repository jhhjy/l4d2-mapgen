# -*- coding: utf-8 -*-
"""R267：打印 srctools BSP lumps 的真实结构。"""
from pathlib import Path
from srctools.bsp import BSP

P = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_c3.bsp")
b = BSP(P)
print("BSP", P.stat().st_size)
print("lumps type", type(b.lumps))
try:
    print("len", len(b.lumps))
except Exception as e:
    print("len error", e)
try:
    print("dir", [x for x in dir(b.lumps) if not x.startswith("_")][:30])
except Exception as e:
    print("dir error", e)
try:
    print("repr", repr(b.lumps)[:1000])
except Exception as e:
    print("repr error", e)
