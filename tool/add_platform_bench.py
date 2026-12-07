# -*- coding: utf-8 -*-
"""在地铁站台尽头加一张长椅（prop_dynamic，solid 0，不挡走位）。

模型 models/props_trainstation/bench_indoor001a.mdl，原始包围盒约
34×89×38；默认放大 1.5 倍后约 51×133×57。原点放在地面上方 30 单位，
让椅脚刚好落地。

用法：
  python add_platform_bench.py <vmf> <x> <y> <z> <count> [--out]
"""
import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path

MODEL = "models/props_trainstation/bench_indoor001a.mdl"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vmf")
    ap.add_argument("x", type=float)
    ap.add_argument("y", type=float)
    ap.add_argument("z", type=float)
    ap.add_argument("count", type=int)
    ap.add_argument("--spacing", type=float, default=160.0)
    ap.add_argument("--out")
    ap.add_argument("--scale", type=float, default=1.5)
    ap.add_argument("--angles", default="0 0 0")
    args = ap.parse_args()

    path = Path(args.vmf)
    text = path.read_text(encoding="utf-8", errors="ignore")
    if '"platform_bench"' in text:
        print(f"SKIP {path.name}: already has platform_bench")
        return 0

    ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
    base = (max(ids) + 10) if ids else 9000

    lines = []
    for i in range(args.count):
        x = args.x + i * args.spacing
        lines.append(f'''entity
{{
"id" "{base + i}"
"classname" "prop_dynamic"
"targetname" "platform_bench"
"model" "{MODEL}"
"origin" "{x:.1f} {args.y:.1f} {args.z:.1f}"
"angles" "{args.angles}"
"modelscale" "{args.scale}"
"solid" "0"
"skin" "0"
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
        bak = path.with_suffix(path.suffix + ".bak-bench-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(path, bak)
        print("backup:", bak.name)
    new_text = text[:idx] + block + text[idx:]
    out.write_text(new_text, encoding="utf-8")
    print(f"OK {out.name}: {args.count} benches at ({args.x},{args.y},{args.z}) scale={args.scale}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
