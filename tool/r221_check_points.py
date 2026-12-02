"""检查候选天桥位置是否落在实体内部。"""
from srctools.math import Vec
from srctools.vmf import VMF

v = VMF.parse(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf.bak-r221b-20261130-124712")
pts = [
    (2360, 1935, 250), (2210, 1935, 250), (2360, 1935, 188),
    (2400, 1935, 250), (2304, 1810, 300), (2360, 1810, 300),
    (2360, 2050, 300), (2500, 1935, 300), (2210, 1810, 300),
]
for p in pts:
    hits = [b for b in v.brushes if b.point_inside(Vec(*p))]
    print(p, "inside" if hits else "air", len(hits))
