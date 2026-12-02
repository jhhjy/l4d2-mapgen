# -*- coding: utf-8 -*-
"""在灯带下方加一排暖白光晕，让自发光灯带看起来真的在发光。

env_sprite + sprites/light_glow03.vmt，additive 渲染，不产生实际光照，
只负责视觉光晕；实际照明仍由已有的 light 实体负责。

用法：
  python add_light_glow.py <vmf> <y> <z> <x_start> <x_end> <count> [--out]
"""
import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path

MODEL = "sprites/light_glow03.vmt"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vmf")
    ap.add_argument("y", type=float)
    ap.add_argument("z", type=float)
    ap.add_argument("x_start", type=float)
    ap.add_argument("x_end", type=float)
    ap.add_argument("count", type=int)
    ap.add_argument("--out")
    ap.add_argument("--scale", type=float, default=0.6)
    ap.add_argument("--color", default="255 236 200")
    args = ap.parse_args()

    path = Path(args.vmf)
    text = path.read_text(encoding="utf-8", errors="ignore")
    if '"platform_light_glow"' in text:
        print(f"SKIP {path.name}: already has platform_light_glow")
        return 0

    ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
    base = (max(ids) + 10) if ids else 9000

    lines = []
    for i in range(args.count):
        t = i / max(1, args.count - 1)
        x = args.x_start + (args.x_end - args.x_start) * t
        lines.append(f'''entity
{{
"id" "{base + i}"
"classname" "env_sprite"
"targetname" "platform_light_glow"
"model" "{MODEL}"
"origin" "{x:.1f} {args.y:.1f} {args.z:.1f}"
"rendermode" "9"
"rendercolor" "{args.color}"
"scale" "{args.scale}"
"spawnflags" "1"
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
        bak = path.with_suffix(path.suffix + ".bak-glow-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(path, bak)
        print("backup:", bak.name)
    new_text = text[:idx] + block + text[idx:]
    out.write_text(new_text, encoding="utf-8")
    print(f"OK {out.name}: {args.count} glows y={args.y} z={args.z} scale={args.scale}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
