# -*- coding: utf-8 -*-
"""列出指定坐标附近的 BSP 道具，辅助避开已有家具。"""

import math
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from plan_round7 import existing_props  # noqa: E402

MAPS = {
    "skyscraper_c1": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
    "skyscraper_c3": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
    "metro_c1": ROOT / "maps" / "campaign" / "metro_c1.bsp",
    "island_c2": ROOT / "maps" / "campaign" / "island_c2.bsp",
}


def main() -> int:
    map_name, x, y, radius = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    props = existing_props(MAPS[map_name])
    rows = []
    for px, py, pz, model, cls in props:
        dist = math.hypot(px - x, py - y)
        if dist <= radius:
            rows.append((dist, px, py, pz, model, cls))
    for row in sorted(rows):
        print(f"{row[0]:7.1f}  ({row[1]:.0f} {row[2]:.0f} {row[3]:.2f})  {row[4]}  {row[5]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
