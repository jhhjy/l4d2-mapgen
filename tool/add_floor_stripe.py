# -*- coding: utf-8 -*-
"""在地铁站台地面加一条黄黑警示线（brush，顶面可见）。

只做一条薄盒子：顶面 `dev/dev_hazzardstripe01a`，其余五面 toolsnodraw。
放在地面上方 1 单位，避免和原地面 z-fight。

用法：
  python add_floor_stripe.py <vmf> <x1> <x2> <y> <width> <z_floor> [--out]
"""
import argparse
import shutil
from datetime import datetime
from pathlib import Path

from srctools import vmf

STRIPE_MAT = "dev/dev_hazzardstripe01a"
NODRAW = "tools/toolsnodraw"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vmf")
    ap.add_argument("x1", type=float)
    ap.add_argument("x2", type=float)
    ap.add_argument("y", type=float)
    ap.add_argument("width", type=float)
    ap.add_argument("z_floor", type=float)
    ap.add_argument("--out")
    ap.add_argument("--lift", type=float, default=1.0)
    ap.add_argument("--height", type=float, default=1.0)
    args = ap.parse_args()

    path = Path(args.vmf)
    text = path.read_text(encoding="utf-8", errors="ignore")
    if '"platform_floor_stripe"' in text:
        print(f"SKIP {path.name}: already has platform_floor_stripe")
        return 0

    v = vmf.VMF.parse(path)
    z_top = args.z_floor + args.lift
    z_bot = z_top - args.height
    y1, y2 = args.y - args.width / 2, args.y + args.width / 2
    x1, x2 = sorted((args.x1, args.x2))
    cx, cy, cz = (x1 + x2) / 2, (y1 + y2) / 2, (z_top + z_bot) / 2

    sides = [
        vmf.Side.from_plane(v, (cx, cy, z_top), (0, 0, -1), STRIPE_MAT),  # 顶面（法线朝内）
        vmf.Side.from_plane(v, (cx, cy, z_bot), (0, 0, 1), NODRAW),       # 底面
        vmf.Side.from_plane(v, (cx, y1, cz), (0, 1, 0), NODRAW),          # 前
        vmf.Side.from_plane(v, (cx, y2, cz), (0, -1, 0), NODRAW),         # 后
        vmf.Side.from_plane(v, (x1, cy, cz), (1, 0, 0), NODRAW),          # 左
        vmf.Side.from_plane(v, (x2, cy, cz), (-1, 0, 0), NODRAW),         # 右
    ]
    sides[0].uaxis = vmf.UVAxis(1, 0, 0, 0, 0.0625)
    sides[0].vaxis = vmf.UVAxis(0, -1, 0, 0, 0.125)
    v.add_brush(vmf.Solid(v, sides=sides))
    v.create_ent(
        classname="info_target",
        targetname="platform_floor_stripe",
        origin=f"{cx:.1f} {cy:.1f} {z_top:.1f}",
    )

    out = Path(args.out) if args.out else path
    if out == path:
        bak = path.with_suffix(path.suffix + ".bak-stripe-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(path, bak)
        print("backup:", bak.name)
    with out.open("w", encoding="utf-8") as fh:
        v.export(fh)
    print(f"OK {out.name}: stripe x={x1}..{x2} y={args.y} w={args.width} z={z_top}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
