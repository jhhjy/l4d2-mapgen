# -*- coding: utf-8 -*-
"""R263：探测低区 z1 平面的可走范围，确认东侧走廊宽度。

只读 BSP brush 点包含测试，不启动游戏。
"""
from __future__ import annotations

from srctools.bsp import BSP
from srctools.math import Vec

ROOT_BSP = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.bsp"


def main() -> int:
    """沿 x/y 网格打印 z1 命中的 brush。"""
    bsp = BSP(ROOT_BSP)
    for y in (1545, 1580, 1600, 1620, 1636, 1660):
        row = []
        for x in range(2180, 2461, 20):
            hit = None
            for i, brush in enumerate(bsp.brushes):
                if all(side.plane.normal.dot(Vec(x, y, 1)) <= side.plane.dist + 0.1 for side in brush.sides):
                    hit = i
                    break
            row.append((x, hit))
        print("y", y, row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
