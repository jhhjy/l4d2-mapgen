# -*- coding: utf-8 -*-
"""把地铁图里的混凝土垂直墙面换成 tile/wall_white01 白瓷砖。

只改竖直面（法线 z 分量接近 0），保留地面/天花板的 concrete_floor_01；
不改 TOOLS/TOOLSNODRAW。默认只统计，加 --apply 才写回。
"""
import argparse
import shutil
from datetime import datetime
from pathlib import Path

from srctools import vmf

WALL_MATS = {
    "concrete/concrete_floor_01",
    "concrete/cinderwall02",
}
TILE_MAT = "tile/wall_white01"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vmf")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args()

    path = Path(args.vmf)
    v = vmf.VMF.parse(path)
    changed = 0
    brushes = 0
    for s in v.brushes:
        mn, mx = s.get_bbox()
        size = (mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
        # 只处理有高度的墙体，避免把地面薄片改成瓷砖
        if size[2] < 80 or max(size[0], size[1]) < 120:
            continue
        hit = False
        for side in s.sides:
            if side.mat not in WALL_MATS:
                continue
            n = side.normal()
            if abs(n.z) < 0.5:
                if args.apply:
                    side.mat = TILE_MAT
                changed += 1
                hit = True
        if hit:
            brushes += 1
    print(f"{path.name}: wall brushes={brushes}, faces={changed}, apply={args.apply}")

    if not args.apply:
        return 0

    out = Path(args.out) if args.out else path
    if out == path:
        bak = path.with_suffix(path.suffix + ".bak-tile-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(path, bak)
        print("backup:", bak.name)
    with out.open("w", encoding="utf-8") as fh:
        v.export(fh)
    print("written:", out, out.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
