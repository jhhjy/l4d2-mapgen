# -*- coding: utf-8 -*-
"""R280C 辅助：比较两份 maze_alone.vmf，找出靠近登台梯段的 brush。

R280B 在游戏内测得梯段中心约 (2137.5, y 1628–1802, z 70–192)，但按包围盒
筛选 campaign 版 VMF 命中 0 个世界刷，需确认哪份 VMF 才是该 BSP 的源。
"""
from __future__ import annotations

import math

from srctools.vmf import VMF

ROOT = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
PT = (2137.5, 1712.5)
PATHS = [rf"{ROOT}\maps\maze_alone.vmf", rf"{ROOT}\maps\campaign\maze_alone.vmf"]


def main() -> int:
    """打印两份 VMF 里离梯段中心最近的 brush 与整体范围。"""
    for path in PATHS:
        vmf = VMF.parse(path)
        print("===", path, "brushes", len(vmf.brushes), "ents", len(vmf.entities))
        best = []
        for solid in vmf.brushes:
            try:
                mn, mx = solid.get_bbox()
            except Exception:
                continue
            cx = (mn.x + mx.x) / 2
            cy = (mn.y + mx.y) / 2
            dist = math.hypot(cx - PT[0], cy - PT[1])
            best.append((round(dist, 1), solid.id,
                         (round(mn.x), round(mn.y), round(mn.z)),
                         (round(mx.x), round(mx.y), round(mx.z))))
        best.sort()
        for row in best[:6]:
            print("   ", row)
        zs = [s.get_bbox() for s in vmf.brushes if s.get_bbox()]
        if zs:
            print("    zmax", max(int(b[1].z) for b in zs), "zmin", min(int(b[0].z) for b in zs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
