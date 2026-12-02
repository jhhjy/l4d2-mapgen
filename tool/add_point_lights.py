# -*- coding: utf-8 -*-
"""给 BSP 追加点光源（light 实体），不重编地图。

用途：城市/地铁里的路灯、站台灯在模型上已有灯罩但没实体光源，
补一组暖色点光，让地面出现光池，改善夜景。

用法：
  python add_point_lights.py <bsp> --lamp x y z --lamp x y z ...
      [--color "255 190 120"] [--brightness 200] [--half 200] [--zero 500]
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
    ap.add_argument("--lamp", nargs=3, action="append", type=float, required=True,
                    metavar=("X", "Y", "Z"))
    ap.add_argument("--color", default="255 190 120")
    ap.add_argument("--brightness", default="200")
    ap.add_argument("--half", default="200")
    ap.add_argument("--zero", default="500")
    ap.add_argument("--target", default="street_lamp_light")
    args = ap.parse_args()

    path = Path(args.bsp)
    bsp = BSP(path)
    vmf = bsp.ents
    if any(e["classname"] == "light" and e["targetname"] == args.target for e in vmf.entities):
        print(f"SKIP {path.name}: already has {args.target}")
        return 0

    ids = [int(e["id"]) for e in vmf.entities if e["id"].isdigit()]
    base = max(ids) + 10 if ids else 9000
    for i, (x, y, z) in enumerate(args.lamp):
        vmf.entities.append(Entity(vmf, {
            "id": str(base + i),
            "classname": "light",
            "targetname": args.target,
            "origin": f"{x:.1f} {y:.1f} {z:.1f}",
            "_light": f"{args.color} {args.brightness}",
            "_fifty_percent_distance": args.half,
            "_zero_percent_distance": args.zero,
            "_constant_attn": "0",
            "_linear_attn": "0",
            "_quadratic_attn": "1",
            "spawnflags": "0",
        }))

    bak = path.with_suffix(path.suffix + ".bak-lights-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(path, bak)
    bsp.save(path)
    print(f"OK {path.name}: {len(args.lamp)} lights, backup {bak.name}, {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
