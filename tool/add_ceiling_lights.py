# -*- coding: utf-8 -*-
"""沿地铁站台顶棚加一排小吸顶灯，给白色吊顶增加细节。

只加 prop_dynamic（solid 0），不改灯光、不重烘。默认模型是
models/props_urban/ceiling_light001.mdl（半径 18、高 13），放大 2.5 倍
后约 90×90×32，贴顶棚底面放置。

用法：
  python add_ceiling_lights.py <vmf> <z_bottom> <y> <x_start> <x_end> <count> [--out]
"""
import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path

MODEL = "models/props_urban/ceiling_light001.mdl"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vmf")
    ap.add_argument("z_bottom", type=float)
    ap.add_argument("y", type=float)
    ap.add_argument("x_start", type=float)
    ap.add_argument("x_end", type=float)
    ap.add_argument("count", type=int)
    ap.add_argument("--out")
    ap.add_argument("--scale", type=float, default=2.5)
    args = ap.parse_args()

    path = Path(args.vmf)
    text = path.read_text(encoding="utf-8", errors="ignore")
    if '"platform_ceiling_light"' in text:
        print(f"SKIP {path.name}: already has platform_ceiling_light")
        return 0

    ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
    base = (max(ids) + 10) if ids else 9000

    lines = []
    for i in range(args.count):
        t = i / max(1, args.count - 1)
        x = args.x_start + (args.x_end - args.x_start) * t
        eid = base + i
        lines.append(f'''entity
{{
"id" "{eid}"
"classname" "prop_dynamic"
"targetname" "platform_ceiling_light"
"model" "{MODEL}"
"origin" "{x:.1f} {args.y:.1f} {args.z_bottom:.1f}"
"angles" "0 0 0"
"modelscale" "{args.scale}"
"solid" "0"
"skin" "0"
"rendercolor" "255 245 225"
"fademaxdist" "2000"
}}
''')
    block = "".join(lines)

    marker = "cameras\n{"
    idx = text.rfind(marker)
    if idx < 0:
        marker = "cameras\r\n{"
        idx = text.rfind(marker)
    if idx < 0:
        print(f"FAIL {path.name}: no cameras block")
        return 2

    out = Path(args.out) if args.out else path
    if out == path:
        bak = path.with_suffix(path.suffix + ".bak-lights-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(path, bak)
        print("backup:", bak.name)
    new_text = text[:idx] + block + text[idx:]
    out.write_text(new_text, encoding="utf-8")
    print(f"OK {out.name}: {args.count} lights z={args.z_bottom} y={args.y} x={args.x_start}..{args.x_end} scale={args.scale}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
