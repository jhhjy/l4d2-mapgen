# -*- coding: utf-8 -*-
"""列出顶面 z=400 且与 deck 平面范围相交的 BSP brush。"""
from srctools.bsp import BSP

P = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\_r257_worlddeck_probe.bsp"
b = BSP(P)
rows = []
for i, br in enumerate(b.brushes):
    mins = [1e9, 1e9, 1e9]; maxs = [-1e9, -1e9, -1e9]
    for side in br.sides:
        pl = side.plane
        nx, ny, nz = pl.normal.x, pl.normal.y, pl.normal.z
        d = pl.dist
        if abs(nx) > 0.99:
            val = d if nx > 0 else -d; mins[0]=min(mins[0],val); maxs[0]=max(maxs[0],val)
        if abs(ny) > 0.99:
            val = d if ny > 0 else -d; mins[1]=min(mins[1],val); maxs[1]=max(maxs[1],val)
        if abs(nz) > 0.99:
            val = d if nz > 0 else -d; mins[2]=min(mins[2],val); maxs[2]=max(maxs[2],val)
    if abs(maxs[2]-400)<0.2 and maxs[0] > -3145 and mins[0] < -3050 and maxs[1] > -340 and mins[1] < -230:
        rows.append((i, [round(v,1) for v in mins]+[round(v,1) for v in maxs], br.contents))
for r in rows[:30]: print("TOP400", r)
print("COUNT", len(rows))
