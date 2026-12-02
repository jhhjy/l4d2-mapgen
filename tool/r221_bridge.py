# -*- coding: utf-8 -*-
"""R221：在 maze_alone 主路加一座横跨走廊的混凝土天桥。

位置在相机 `2400 1935` 西侧一格：x 2150..2270、y 1800..2050、z 300..328。
天桥两端嵌入两侧墙，不落柱，底面距地面约 180，BOT 可从下方通行。
"""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import Side, Solid, VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
MAT = "concrete/cinderwall02"

# 六个面的中心点与朝外法线
FACES = [
    (Vec(2150, 1925, 314), Vec(-1, 0, 0)),  # 西端
    (Vec(2270, 1925, 314), Vec(1, 0, 0)),   # 东端
    (Vec(2210, 1800, 314), Vec(0, -1, 0)),  # 南侧
    (Vec(2210, 2050, 314), Vec(0, 1, 0)),   # 北侧
    (Vec(2210, 1925, 300), Vec(0, 0, -1)),  # 底面
    (Vec(2210, 1925, 328), Vec(0, 0, 1)),   # 顶面
]


def main() -> None:
    """追加天桥 brush 并保存，重复执行时跳过。"""
    vmf = VMF.parse(VMF_PATH)
    bak = VMF_PATH.with_suffix(".vmf.bak-r221-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(VMF_PATH, bak)
    sides = []
    for pos, normal in FACES:
        side = Side.from_plane(vmf, pos, normal, MAT)
        # vbsp 按点序判断朝外；from_plane 生成的点序在这里需要翻转
        p1, p2, p3 = side.planes
        side.planes = [p1, p3, p2]
        sides.append(side)
    vmf.brushes.append(Solid(vmf, sides=sides))
    with VMF_PATH.open("w", encoding="utf-8", newline="\n") as f:
        vmf.export(f)
    print(f"OK {VMF_PATH.stat().st_size} bytes backup={bak.name}")


if __name__ == "__main__":
    main()
