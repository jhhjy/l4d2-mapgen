# -*- coding: utf-8 -*-
"""给地铁站台顶棚加一排自发光灯带 + 低亮度点光源。

灯带用 brush 做：底面贴 `lights/fluorescentcool003a`（LightmappedGeneric，
$selfillum 1），其余五面 toolsnodraw，所以只看到一条亮带。
点光源用 light 实体，亮度压低，避免把白色吊顶推过曝。

用法：
  python add_ceiling_strips.py <vmf> <z_top> <y> <x_start> <x_end> <count> [--out]
"""
import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path

from srctools import vmf
from srctools.math import Vec

LIGHT_MAT = "lights/fluorescentcool003a"
HOUSING_MAT = "metal/metal_corrugated03a"
NODRAW = "tools/toolsnodraw"


def add_box(v, mins, maxs, axis):
    """加一个只有底面可见的薄盒子。"""
    x1, y1, z1 = mins
    x2, y2, z2 = maxs
    cx, cy, cz = (x1 + x2) / 2, (y1 + y2) / 2, (z1 + z2) / 2
    sides = [
        vmf.Side.from_plane(v, (cx, cy, z1), (0, 0, 1), LIGHT_MAT),    # 底面（法线朝内）
        vmf.Side.from_plane(v, (cx, cy, z2), (0, 0, -1), NODRAW),      # 顶面
        vmf.Side.from_plane(v, (cx, y1, cz), (0, 1, 0), HOUSING_MAT),   # 前
        vmf.Side.from_plane(v, (cx, y2, cz), (0, -1, 0), HOUSING_MAT),  # 后
        vmf.Side.from_plane(v, (x1, cy, cz), (1, 0, 0), HOUSING_MAT),   # 左
        vmf.Side.from_plane(v, (x2, cy, cz), (-1, 0, 0), HOUSING_MAT),  # 右
    ]
    # 底面 UV：让灯管贴图的长边跟着灯带长边
    if axis == "y":
        sides[0].uaxis = vmf.UVAxis(0, 1, 0, 0, 0.5)
        sides[0].vaxis = vmf.UVAxis(-1, 0, 0, 0, 0.09375)
    else:
        sides[0].uaxis = vmf.UVAxis(1, 0, 0, 0, 0.5)
        sides[0].vaxis = vmf.UVAxis(0, -1, 0, 0, 0.125)
    solid = vmf.Solid(v, sides=sides)
    v.add_brush(solid)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vmf")
    ap.add_argument("z_top", type=float)
    ap.add_argument("y", type=float)
    ap.add_argument("x_start", type=float)
    ap.add_argument("x_end", type=float)
    ap.add_argument("count", type=int)
    ap.add_argument("--out")
    ap.add_argument("--length", type=float, default=240.0)
    ap.add_argument("--width", type=float, default=24.0)
    ap.add_argument("--height", type=float, default=12.0)
    ap.add_argument("--axis", choices=("x", "y"), default="x")
    ap.add_argument("--brightness", type=int, default=60)
    args = ap.parse_args()

    path = Path(args.vmf)
    text = path.read_text(encoding="utf-8", errors="ignore")
    if '"platform_strip_light"' in text:
        print(f"SKIP {path.name}: already has platform_strip_light")
        return 0

    v = vmf.VMF.parse(path)
    ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
    base = (max(ids) + 10) if ids else 9000

    for i in range(args.count):
        t = i / max(1, args.count - 1)
        x = args.x_start + (args.x_end - args.x_start) * t
        if args.axis == "y":
            x1, x2 = x - args.width / 2, x + args.width / 2
            y1, y2 = args.y - args.length / 2, args.y + args.length / 2
        else:
            x1, x2 = x - args.length / 2, x + args.length / 2
            y1, y2 = args.y - args.width / 2, args.y + args.width / 2
        z1, z2 = args.z_top - args.height, args.z_top
        add_box(v, (x1, y1, z1), (x2, y2, z2), args.axis)
        # 点光源放在灯带下方一点
        v.create_ent(
            classname="light",
            targetname="platform_strip_light",
            origin=f"{x:.1f} {args.y:.1f} {args.z_top - args.height - 8:.1f}",
            _light=f"255 245 225 {args.brightness}",
            _distance="320",
        )

    out = Path(args.out) if args.out else path
    if out == path:
        bak = path.with_suffix(path.suffix + ".bak-strips-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(path, bak)
        print("backup:", bak.name)
    with out.open("w", encoding="utf-8") as fh:
        v.export(fh)
    print(f"OK {out.name}: {args.count} strips z_top={args.z_top} y={args.y} x={args.x_start}..{args.x_end} bright={args.brightness}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
