# -*- coding: utf-8 -*-
"""直接往 BSP entity lump 里加 prop_dynamic 小道具，不重编地图。

适合纸堆、餐盒、杯子这类不影响走位的地面小物；不跑 vbsp/vrad，
保留 lightmap、cubemap、静态道具和 nav。

用法：
  python add_bsp_props.py <bsp> <model> <target> <x> <y> <z> [--count 1]
      [--spacing 60] [--angles "0 0 0"] [--scale 1.0]
"""
import argparse
import shutil
from datetime import datetime
from pathlib import Path

from srctools.bsp import BSP
from srctools.vmf import Entity


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bsp")
    ap.add_argument("model")
    ap.add_argument("target")
    ap.add_argument("x", type=float)
    ap.add_argument("y", type=float)
    ap.add_argument("z", type=float)
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--spacing", type=float, default=60.0)
    ap.add_argument("--angles", default="0 0 0")
    ap.add_argument("--scale", type=float, default=1.0)
    args = ap.parse_args()

    path = Path(args.bsp)
    bsp = BSP(path)
    vmf = bsp.ents
    if any(e["classname"] == "prop_dynamic" and e["targetname"] == args.target for e in vmf.entities):
        print(f"SKIP {path.name}: already has {args.target}")
        return 0

    ids = [int(e["id"]) for e in vmf.entities if e["id"].isdigit()]
    base = max(ids) + 10 if ids else 9000
    for i in range(args.count):
        vmf.entities.append(Entity(vmf, {
            "id": str(base + i),
            "classname": "prop_dynamic",
            "targetname": args.target,
            "model": args.model,
            "origin": f"{args.x + i * args.spacing:.1f} {args.y:.1f} {args.z:.1f}",
            "angles": args.angles,
            "modelscale": str(args.scale),
            "solid": "0",
            "skin": "0",
            "fademaxdist": "2000",
        }))

    bak = path.with_suffix(path.suffix + ".bak-bspprop-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(path, bak)
    bsp.save(path)
    print(f"OK {path.name}: {args.count}x {args.target}, backup {bak.name}, {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
