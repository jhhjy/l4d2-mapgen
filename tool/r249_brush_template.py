# -*- coding: utf-8 -*-
"""R249：生成单块 brush 的 VMF 模板，用于给 maze_c2 注入 U 型高台。

只生成模板文件，不改正式地图。
"""
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF

OUT = Path(r"D:\L4D2_Work\r249_maze_c2_stage\brush_template.vmf")
vmf = VMF()
# 一个 80×64×32 的台阶，坐标仅用于观察 plane 绕序。
vmf.add_brush(vmf.make_prism(Vec(1760, 1360, 0), Vec(1840, 1424, 32), "concrete/cinderwall02"))
vmf.export(OUT.open("w", encoding="utf-8"))
print("WROTE", OUT, OUT.stat().st_size)
