# -*- coding: utf-8 -*-
"""把地铁顶棚的底面从混凝土换成白色金属吊顶。

只改指定 brush 的向下那一面（normal.z < -0.5），不动地面、侧墙、train 侧面。
用法：
  python retexture_canopy.py <vmf> [brush_id ...] --out <out.vmf>
"""
import argparse
import shutil
from datetime import datetime
from pathlib import Path

from srctools import vmf

OLD_MAT = "concrete/concrete_floor_01"
NEW_MAT = "metal/ceiling_white01"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vmf")
    ap.add_argument("brush_ids", nargs="+", type=int)
    ap.add_argument("--out")
    args = ap.parse_args()

    path = Path(args.vmf)
    v = vmf.VMF.parse(path)
    changed = 0
    for s in v.brushes:
        if s.id not in args.brush_ids:
            continue
        for side in s.sides:
            # srctools 的 Side.normal() 对本图 brush 是朝内的：底面法线是 +Z。
            if side.mat == OLD_MAT and side.normal().z > 0.5:
                side.mat = NEW_MAT
                changed += 1
    print(f"{path.name}: changed bottom faces = {changed}")

    if not changed:
        return 0

    out = Path(args.out) if args.out else path
    if out == path:
        bak = path.with_suffix(path.suffix + ".bak-ceiling-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(path, bak)
        print("backup:", bak.name)
    with out.open("w", encoding="utf-8") as fh:
        v.export(fh)
    print("written:", out, out.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
