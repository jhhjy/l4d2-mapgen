# -*- coding: utf-8 -*-
"""R264：检查候选灯位是否在实体 brush 内，避免把灯埋进墙里。

只读 BSP 点测，不启动游戏。
"""
from __future__ import annotations

from pathlib import Path

from srctools.bsp import BSP
from srctools.math import Vec

BSP_PATH = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\skyscraper_c2.bsp")
POINTS = [
    (-3025, -280, 440),
    (-3040, -280, 452),
    (-3040, -280, 460),
    (-3045, -280, 452),
    (-3035, -280, 452),
]


def main() -> int:
    """逐点判断是否被实体 brush 包含。"""
    bsp = BSP(BSP_PATH)
    for x, y, z in POINTS:
        hits = []
        for i, brush in enumerate(bsp.brushes):
            if all(side.plane.normal.dot(Vec(x, y, z)) <= side.plane.dist + 0.05 for side in brush.sides):
                mats = {str(s.texinfo._info.mat) for s in brush.sides}
                # 触发器体积不是实体墙，不能作为“灯埋墙”的依据。
                if mats == {"TOOLS/TOOLSTRIGGER"}:
                    continue
                hits.append((i, sorted(mats)))
        print((x, y, z), "SOLID" if hits else "AIR", hits[:5])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
