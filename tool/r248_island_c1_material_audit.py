# -*- coding: utf-8 -*-
"""R248：island_c1 BSP 面材质与空间分布只读审计。

目的：判断岸线可见的米色台地到底绑定 island_sand、island_concrete 还是别的材质，
避免“改了 5,520 处水下沙面但镜头画面没变”这类假改动。
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from srctools.bsp import BSP as BSPFile

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
OUT = ROOT / "reports" / "r248_island_c1_material_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    """统计每种材质的面数、面积、法线与包围盒。"""
    b = BSPFile(str(BSP))
    stats: dict[str, dict] = defaultdict(lambda: {
        "faces": 0,
        "area": 0.0,
        "up_faces": 0,
        "up_area": 0.0,
        "side_faces": 0,
        "z": [float("inf"), float("-inf")],
        "x": [float("inf"), float("-inf")],
        "y": [float("inf"), float("-inf")],
    })
    for f in b.faces:
        mat = f.texinfo._info.mat
        s = stats[mat]
        s["faces"] += 1
        s["area"] += f.area
        normal = f.plane.normal
        s["up_faces"] += 1 if normal.z > 0.7 else 0
        s["side_faces"] += 1 if abs(normal.z) <= 0.7 else 0
        if normal.z > 0.7:
            s["up_area"] += f.area
        for e in f.edges:
            for p in (e.a, e.b):
                s["x"][0] = min(s["x"][0], p.x)
                s["x"][1] = max(s["x"][1], p.x)
                s["y"][0] = min(s["y"][0], p.y)
                s["y"][1] = max(s["y"][1], p.y)
                s["z"][0] = min(s["z"][0], p.z)
                s["z"][1] = max(s["z"][1], p.z)

    out_stats = {}
    for mat, s in sorted(stats.items(), key=lambda kv: kv[1]["area"], reverse=True):
        out_stats[mat] = {
            **s,
            "area": round(s["area"], 2),
            "up_area": round(s["up_area"], 2),
            "z": [round(s["z"][0], 2), round(s["z"][1], 2)],
            "x": [round(s["x"][0], 2), round(s["x"][1], 2)],
            "y": [round(s["y"][0], 2), round(s["y"][1], 2)],
        }

    # 记录相机附近（半径 1400）岛岸面上方可见面，帮助判断镜头里是什么。
    cam = (-3000.0, -3000.0, 262.0)
    near = []
    for i, f in enumerate(b.faces):
        if f.plane.normal.z <= 0.7:
            continue
        pts = [p for e in f.edges for p in (e.a, e.b)]
        if not pts:
            continue
        cx = sum(p.x for p in pts) / len(pts)
        cy = sum(p.y for p in pts) / len(pts)
        cz = sum(p.z for p in pts) / len(pts)
        dist = ((cx - cam[0]) ** 2 + (cy - cam[1]) ** 2 + (cz - cam[2]) ** 2) ** 0.5
        if dist <= 1400:
            near.append({
                "face": i,
                "material": f.texinfo._info.mat,
                "center": [round(cx, 1), round(cy, 1), round(cz, 1)],
                "z": round(f.plane.dist, 1),
                "area": round(f.area, 1),
                "dist": round(dist, 1),
            })
    near.sort(key=lambda x: x["dist"])

    out = {
        "round": "R248",
        "map": "island_c1",
        "audit_only": True,
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP), "faces": len(b.faces)},
        "materials": out_stats,
        "camera": {"pos": list(cam), "near_up_faces": near[:70]},
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "camera"}, ensure_ascii=False, indent=2))
    print("CAMERA_NEAR_TOP")
    for x in near[:20]:
        print(x)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
