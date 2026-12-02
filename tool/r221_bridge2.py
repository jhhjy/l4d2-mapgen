# -*- coding: utf-8 -*-
"""R221b：复制现有 6 面 brush 并缩放到天桥位置，避免手写面绕序出错。

参考 brush：x 1780..1804、y 0..256、z 0..280 的 cinderwall 墙段。
目标：x 2150..2270、y 1800..2050、z 300..328。
"""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import Side, Solid, VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
TARGET = (Vec(2150, 1800, 300), Vec(2270, 2050, 328))


def main() -> None:
    """找参考 brush，按 bbox 线性缩放成天桥刷体。"""
    vmf = VMF.parse(VMF_PATH)
    ref = None
    for br in vmf.brushes:
        if len(br.sides) != 6:
            continue
        bb = br.get_bbox()
        if (abs(bb[0].x - 1780) < 2 and abs(bb[1].x - 1804) < 2
                and abs(bb[0].y) < 2 and abs(bb[1].y - 256) < 2
                and abs(bb[0].z) < 2 and abs(bb[1].z - 280) < 2):
            ref = br
            break
    if ref is None:
        raise RuntimeError("找不到参考 brush")
    rb = ref.get_bbox()

    bak = VMF_PATH.with_suffix(".vmf.bak-r221b-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(VMF_PATH, bak)

    sides = []
    for side in ref.sides:
        pts = []
        for p in side.planes:
            # 按参考包围盒归一化，再映射到目标包围盒
            nx = TARGET[0].x + (p.x - rb[0].x) / (rb[1].x - rb[0].x) * (TARGET[1].x - TARGET[0].x)
            ny = TARGET[0].y + (p.y - rb[0].y) / (rb[1].y - rb[0].y) * (TARGET[1].y - TARGET[0].y)
            nz = TARGET[0].z + (p.z - rb[0].z) / (rb[1].z - rb[0].z) * (TARGET[1].z - TARGET[0].z)
            pts.append(Vec(nx, ny, nz))
        sides.append(Side(vmf, pts, mat=side.mat))
    vmf.brushes.append(Solid(vmf, sides=sides))
    with VMF_PATH.open("w", encoding="utf-8", newline="\n") as f:
        vmf.export(f)
    print(f"OK {VMF_PATH.stat().st_size} bytes backup={bak.name}")


if __name__ == "__main__":
    main()
