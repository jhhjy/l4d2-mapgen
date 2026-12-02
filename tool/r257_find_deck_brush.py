# -*- coding: utf-8 -*-
"""在 worlddeck BSP 里按 bbox 找 deck brush，打印 contents。"""
from srctools.bsp import BSP

P = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\_r257_worlddeck_probe.bsp"
b = BSP(P)
target = [-3141, -3055, -335, -236, 376, 400]
found = 0
for i, br in enumerate(b.brushes):
    mins = [1e9, 1e9, 1e9]
    maxs = [-1e9, -1e9, -1e9]
    for side in br.sides:
        pl = side.plane
        nx, ny, nz = (pl.normal.x, pl.normal.y, pl.normal.z)
        d = pl.dist
        if abs(nx) > 0.99:
            val = d if nx > 0 else -d
            mins[0] = min(mins[0], val); maxs[0] = max(maxs[0], val)
        if abs(ny) > 0.99:
            val = d if ny > 0 else -d
            mins[1] = min(mins[1], val); maxs[1] = max(maxs[1], val)
        if abs(nz) > 0.99:
            val = d if nz > 0 else -d
            mins[2] = min(mins[2], val); maxs[2] = max(maxs[2], val)
    bb = [round(v, 1) for v in mins] + [round(v, 1) for v in maxs]
    if all(abs(bb[j] - target[j]) < 0.2 for j in range(6)):
        found += 1
        print("DECK_BRUSH", i, "contents", br.contents, "bb", bb)
print("FOUND", found)
