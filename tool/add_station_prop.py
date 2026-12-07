# -*- coding: utf-8 -*-
"""往地铁 VMF 里插入一个或多个静态/动态 prop（不挡走位）。

默认 prop_dynamic + solid 0，只做视觉细节。
自动随机生成 id，插在 cameras 块前；原地写会备份 .bak-prop-*。

用法：
  python add_station_prop.py <vmf> <model> <target> <x> <y> <z> <count>
      [--spacing 160] [--angles "0 0 0"] [--scale 1.0] [--out PATH]
"""
import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vmf")
    ap.add_argument("model")
    ap.add_argument("target")
    ap.add_argument("x", type=float)
    ap.add_argument("y", type=float)
    ap.add_argument("z", type=float)
    ap.add_argument("count", type=int)
    ap.add_argument("--spacing", type=float, default=160.0)
    ap.add_argument("--angles", default="0 0 0")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--classname", default="prop_dynamic")
    ap.add_argument("--solid", default="0")
    ap.add_argument("--out")
    args = ap.parse_args()

    path = Path(args.vmf)
    text = path.read_text(encoding="utf-8", errors="ignore")
    if f'"{args.target}"' in text:
        print(f"SKIP {path.name}: already has {args.target}")
        return 0

    ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
    base = (max(ids) + 10) if ids else 9000

    lines = []
    for i in range(args.count):
        x = args.x + i * args.spacing
        lines.append(f'''entity
{{
"id" "{base + i}"
"classname" "{args.classname}"
"targetname" "{args.target}"
"model" "{args.model}"
"origin" "{x:.1f} {args.y:.1f} {args.z:.1f}"
"angles" "{args.angles}"
"modelscale" "{args.scale}"
"solid" "{args.solid}"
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
        bak = path.with_suffix(path.suffix + ".bak-prop-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(path, bak)
        print("backup:", bak.name)
    out.write_text(text[:idx] + block + text[idx:], encoding="utf-8")
    print(f"OK {out.name}: {args.count}x {args.target} at ({args.x},{args.y},{args.z}) scale={args.scale}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
