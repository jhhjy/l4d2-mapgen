# -*- coding: utf-8 -*-
"""通用 prop 落地审计：支持 uniformscale，输出底部离地排名。

用法：python audit_prop_ground.py <vmf> <bsp> [out.json]
只读，不改地图。
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

from plan_round7 import BSP, find_floor, model_hull

BLOCK_RE = re.compile(r"\{[^{}]*\}", re.S)
SKIP_MODEL = re.compile(r"props_foliage|props_buildings|props_equipment/metalladder|props_downtown/window")


def kv(block: str, key: str) -> str:
    m = re.search(r'"' + re.escape(key) + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else ""


def main() -> int:
    vmf = Path(sys.argv[1])
    bsp_path = Path(sys.argv[2])
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else vmf.with_name(vmf.stem + "_ground_audit.json")
    bsp = BSP(bsp_path)
    rows = []
    for m in BLOCK_RE.finditer(vmf.read_text(encoding="utf-8", errors="replace")):
        b = m.group(0)
        cls = kv(b, "classname")
        model = kv(b, "model")
        if not cls.startswith("prop_") or SKIP_MODEL.search(model):
            continue
        try:
            x, y, z = [float(v) for v in kv(b, "origin").split()[:3]]
            scale = float(kv(b, "uniformscale") or 1)
        except Exception:
            continue
        try:
            hmin, hmax = model_hull(model)
        except Exception:
            continue
        base = z + hmin[2] * scale
        floor = find_floor(bsp, x, y, z + 350, z - 20)
        if not floor:
            continue
        gap = round(base - floor[0], 2)
        rows.append({
            "class": cls, "target": kv(b, "targetname"), "model": model,
            "x": x, "y": y, "z": z, "scale": scale,
            "base_z": round(base, 2), "floor_z": round(floor[0], 2), "gap": gap,
            "floor_mat": floor[1],
        })
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"rows={len(rows)}")
    for r in sorted(rows, key=lambda r: -r["gap"])[:25]:
        print(f"gap={r['gap']:8.1f} scale={r['scale']:.2f} floor={r['floor_z']:8.1f} base={r['base_z']:8.1f} {r['model']} {r['target']}")
    print(f"gap>5: {sum(1 for r in rows if r['gap'] > 5)} / gap>16: {sum(1 for r in rows if r['gap'] > 16)}")
    print(f"[WRITE] {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
