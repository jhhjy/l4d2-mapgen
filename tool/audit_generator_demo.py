# -*- coding: utf-8 -*-
"""审计生成器 Demo 的 prop 离地/拥挤；用于定位“浮空物”和杂乱来源。

只读，输出 reports/generator_demo_audit_20261124.json。
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from plan_round7 import BSP, find_floor, model_hull

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "_demo_wheat" / "_smoke2" / "wheat_demo.vmf"
BSP_PATH = ROOT / "maps" / "_demo_wheat" / "_smoke2" / "wheat_demo.bsp"
OUT = ROOT / "reports" / "generator_demo_audit_20261124.json"

BLOCK_RE = re.compile(r"\{[^{}]*\}", re.S)
SKIP_MODEL = re.compile(r"props_foliage|props_buildings|props_equipment/metalladder|props_downtown/window|props_water|props_unique/water|props_vehicles/airboat")


def kv(block: str, key: str) -> str:
    m = re.search(r'"' + re.escape(key) + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else ""


def main() -> int:
    text = VMF.read_text(encoding="utf-8", errors="replace")
    bsp = BSP(BSP_PATH)
    rows = []
    classes = {}
    for m in BLOCK_RE.finditer(text):
        b = m.group(0)
        cls = kv(b, "classname")
        if not cls.startswith("prop_"):
            continue
        model = kv(b, "model")
        try:
            x, y, z = [float(v) for v in kv(b, "origin").split()[:3]]
        except Exception:
            continue
        classes[cls] = classes.get(cls, 0) + 1
        if SKIP_MODEL.search(model):
            continue
        try:
            hmin, hmax = model_hull(model)
            base = z + hmin[2]
            height = hmax[2] - hmin[2]
        except Exception:
            continue
        floor = find_floor(bsp, x, y, z + 300, z - 20)
        if not floor:
            continue
        floor_z = floor[0]
        gap = round(base - floor_z, 2)
        rows.append({
            "class": cls, "model": model, "x": x, "y": y, "z": z,
            "base_z": round(base, 2), "floor_z": round(floor_z, 2),
            "gap": gap, "height": round(height, 2), "floor_mat": floor[1],
            "target": kv(b, "targetname"),
            "nearest": None, "cluster": 0,
        })

    for r in rows:
        near = None
        cnt = 0
        for q in rows:
            if q is r:
                continue
            d = math.hypot(r["x"] - q["x"], r["y"] - q["y"])
            if d <= 220:
                cnt += 1
            if abs(r["z"] - q["z"]) > 120:
                continue
            if near is None or d < near:
                near = d
        r["nearest"] = round(near, 1) if near is not None else None
        r["cluster"] = cnt

    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print("classes", classes)
    print("prop rows", len(rows))
    print("\n== gap > 8 ==")
    for r in sorted([x for x in rows if x["gap"] > 8], key=lambda x: -x["gap"]):
        print(f"gap={r['gap']:8.1f} cluster={r['cluster']:2d} z={r['z']:8.1f} floor={r['floor_z']:8.1f} {r['model']} {r['target']}")
    print("\n== gap 3..8 ==")
    for r in sorted([x for x in rows if 3 < x["gap"] <= 8], key=lambda x: -x["gap"])[:30]:
        print(f"gap={r['gap']:8.1f} cluster={r['cluster']:2d} {r['model']} {r['target']}")
    print("\n== top cluster ==")
    for r in sorted(rows, key=lambda x: -x["cluster"])[:30]:
        print(f"cluster={r['cluster']:2d} near={r['nearest']:5.0f} gap={r['gap']:6.1f} {r['model']}")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
