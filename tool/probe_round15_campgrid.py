# -*- coding: utf-8 -*-
"""只读：按指定参考高度打印营地/农场局部地面网格。"""
from plan_round7 import BSP, ROOT, find_floor

SITES = [
    ("island_c1", (1580, 240), 420, 60, 690),
    ("island_c2", (-1700, -1900), 480, 60, 1205),
    ("island_c3", (1990, 1690), 420, 60, 845),
    ("wheat_c1", (1700, 2800), 480, 60, 519),
    ("wheat_c1b", (2450, 1150), 420, 60, 519),
]

for map_name, (cx, cy), span, step, ref in SITES:
    real_map = map_name.rstrip("b")
    bsp_path = ROOT / "maps" / ("campaign" if real_map != "maze_alone" else "") / f"{real_map}.bsp"
    bsp = BSP(bsp_path)
    print(f"\n## {map_name} center=({cx},{cy}) ref={ref}")
    n = span // step
    header = "      " + " ".join(f"{cx+ix*step:7.0f}" for ix in range(-n, n + 1))
    print(header)
    for iy in range(-n, n + 1):
        y = cy + iy * step
        row = []
        for ix in range(-n, n + 1):
            x = cx + ix * step
            f = find_floor(bsp, x, y, ref + 320, ref)
            if f is None:
                row.append("   .   ")
            else:
                z, mat = f
                row.append(f"{z:7.1f}")
        print(f"{y:6.0f} " + " ".join(row))
