# -*- coding: utf-8 -*-
"""R236：按海拔统计海岸草面。"""
from __future__ import annotations

import re
from pathlib import Path

import r236_coast_grass_stats as g

TEXT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c2.vmf").read_text(
    encoding="utf-8", errors="ignore"
)
COORD = re.compile(r"\(([-0-9.]+) ([-0-9.]+) ([-0-9.]+)\)")


def main() -> None:
    """输出候选数量。"""
    pairs = []
    for solid in g.parse_solids(TEXT):
        if '"material" "coord2map/island_grass"' not in solid:
            continue
        pts = [tuple(map(float, m.groups())) for m in COORD.finditer(solid)]
        maxh = max(max(abs(x), abs(y)) for x, y, z in pts)
        zmax = max(z for _, _, z in pts)
        if maxh > 4000:
            pairs.append((zmax, maxh))
    print("TOTAL", len(pairs))
    for lim in (40, 60, 80, 120, 200):
        print("ZMAX<", lim, sum(1 for z, _ in pairs if z < lim))
    print("LOW", sorted(z for z, _ in pairs)[:20])


if __name__ == "__main__":
    main()
