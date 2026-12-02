# 打印四张图目标区域内的既有道具坐标，便于人工挑选落点
import math
from pathlib import Path
from plan_round7 import ROOT, BSP, existing_props

regions = {
    "metro_c1": (-1300, -1050, 500),
    "metro_c2": (-2400, 300, 500),
    "metro_c3": (-2300, 250, 450),
    "skyscraper_c1": (-1950, -2100, 450),
}
for mapname, (cx, cy, rad) in regions.items():
    p = ROOT / "maps" / ("campaign" if mapname != "maze_alone" else "") / f"{mapname}.bsp"
    props = existing_props(p)
    print(f"=== {mapname} around ({cx},{cy}) ===")
    for px, py, pz, pm, pc in sorted(props, key=lambda q: math.hypot(q[0]-cx, q[1]-cy)):
        d = math.hypot(px-cx, py-cy)
        if d <= rad:
            print(f"  d={d:6.1f}  ({px:7.0f},{py:7.0f},{pz:7.2f})  {pm}")
