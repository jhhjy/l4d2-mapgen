# -*- coding: utf-8 -*-
"""R237：统计 c3 低海拔海岸草地顶面。"""
from __future__ import annotations

import re
from pathlib import Path

import r236_coast_grass_stats as g

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c3.vmf")
COORD = re.compile(r"\(([-0-9.]+) ([-0-9.]+) ([-0-9.]+)\)")


def main() -> None:
    """输出候选数量与最低高度。"""
    text = VMF.read_text(encoding="utf-8", errors="ignore")
    pairs = []
    for solid in g.parse_solids(text):
        if '"material" "coord2map/island_grass"' not in solid:
            continue
        pts = [tuple(map(float, m.groups())) for m in COORD.finditer(solid)]
        maxh = max(max(abs(x), abs(y)) for x, y, z in pts)
        zmax = max(z for _, _, z in pts)
        if maxh > 4000:
            pairs.append((zmax, maxh))
    print("TOTAL", len(pairs))
    for lim in (60, 80, 120, 200, 300):
        print("ZMAX<", lim, sum(1 for z, _ in pairs if z < lim))
    print("LOW", sorted(z for z, _ in pairs)[:25])


if __name__ == "__main__":
    main()
