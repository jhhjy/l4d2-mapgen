# -*- coding: utf-8 -*-
"""R244：只读空间审计，找出 metro_c2 站台边缘的可站立开敞点。

检查 (-2800,-480,-672) 是否被 brush 包围，并列出 z=-672 的大地板 brush。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c2.vmf"
OUT = ROOT / "reports" / "r244_metro_c2_space_audit.json"
POINTS = [(-2800, -480, -672), (-2800, -480, -650), (-2800, -480, -608)]


def box(bb):
    """srctools 的 get_bbox 返回 (mins,maxs) 元组。"""
    lo, hi = bb
    return {
        "mins": [lo.x, lo.y, lo.z],
        "maxs": [hi.x, hi.y, hi.z],
    }


def contains(bb, p, tol=1.0):
    lo, hi = bb
    return (
        lo.x - tol <= p[0] <= hi.x + tol
        and lo.y - tol <= p[1] <= hi.y + tol
        and lo.z - tol <= p[2] <= hi.z + tol
    )


def main() -> int:
    d = vmf.VMF.parse(VMF)
    hits = {f"{p[0]},{p[1]},{p[2]}": [] for p in POINTS}
    for b in d.brushes:
        bb = b.get_bbox()
        for p in POINTS:
            if contains(bb, p):
                hits[f"{p[0]},{p[1]},{p[2]}"].append(
                    {
                        "id": b.id,
                        **box(bb),
                        "mats": sorted({str(s.mat) for s in b.sides}),
                    }
                )

    floors = []
    for b in d.brushes:
        bb = b.get_bbox()
        lo, hi = bb
        if abs(hi.z + 672) < 0.1:
            area = (hi.x - lo.x) * (hi.y - lo.y)
            floors.append(
                {
                    "id": b.id,
                    "area": round(area),
                    **box(bb),
                    "mats": sorted({str(s.mat) for s in b.sides}),
                }
            )
    floors.sort(key=lambda x: x["area"], reverse=True)

    strips = []
    for b in d.brushes:
        if b.id in (15307, 15314, 16196, 16203, 17089, 17096, 17981, 17988):
            strips.append({"id": b.id, **box(b.get_bbox()), "mats": sorted({str(s.mat) for s in b.sides})})

    audit = {"hits": hits, "large_floors": floors[:25], "strips": strips}
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
