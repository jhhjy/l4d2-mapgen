# -*- coding: utf-8 -*-
"""R408：wheat 路面「严格内部」复算（排除共享边界伪重叠）。

与 R405 的 island 版同源，改了三处口径：
  1) 路面材质：wheat 是农场图，路面材质为 `coord2map/farm_rut`（island 是 blacktop_ext_*）；
  2) 路宽：wheat 走 `--farm` 分支，`roadW = u(9)` ≈ 354.33u（island 是 u(5)）；
  3) 对照：同一脚本同时审「旧 r337full」和「新 r407w」，用同一把尺子看差异。

指标口径与 R405 v2 一致：
  * 未覆盖 = 一个三角形都没命中（缺口）；
  * 同面重叠 = 同一采样点被 ≥2 个 z 差 ≤2u 的三角形覆盖；
  * 设计分层 = 命中之间 z 差 >10u（广场/路面叠层，不算缺陷）；
  * 最大斜接比 = 折点半宽 / 理论半宽（1.0 表示无外扩，≥1.5 视为尖刺风险）。
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

ART = Path(r"D:\L4D2_Work\ALL15_gen\wheat")
OUT_JSON = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r408_wheat_strict_overlap.json")
U_PER_M = 39.3700787
MAT_KEY = "blacktop_ext"         # wheat 真路面：blacktop_ext_01/02/04 混铺（farm_rut 只是车辙装饰，实测 0 命中）
ROAD_W = 9 * U_PER_M             # --farm 分支 roadW = u(9)


def road_top_tris(vmf_path: Path):
    """取出路面材质水平顶面的三角形（含平均 z）。"""
    txt = vmf_path.read_text(encoding="utf-8", errors="ignore")
    tris = []
    for m in re.finditer(r"side\s*\{(.*?)\n\s*\}", txt, re.S):
        block = m.group(1)
        if MAT_KEY not in block:
            continue
        pm = re.search(r'"plane"\s*"\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)"', block)
        if not pm:
            continue
        pts = [[float(t) for t in g.split()] for g in pm.groups()]
        (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = pts
        ux, uy, uz = x2 - x1, y2 - y1, z2 - z1
        vx, vy, vz = x3 - x1, y3 - y1, z3 - z1
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        if abs(nz / ln) < 0.9:
            continue
        tris.append(((x1, y1), (x2, y2), (x3, y3), (z1 + z2 + z3) / 3.0))
    return tris


def in_tri(p, a, b, c) -> bool:
    """二维点是否在三角形内（含边界，0.01u 容差）。"""
    px, py = p
    d1 = (b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])
    d2 = (c[0] - b[0]) * (py - b[1]) - (c[1] - b[1]) * (px - b[0])
    d3 = (a[0] - c[0]) * (py - c[1]) - (a[1] - c[1]) * (px - c[0])
    neg = (d1 < -0.01) or (d2 < -0.01) or (d3 < -0.01)
    pos = (d1 > 0.01) or (d2 > 0.01) or (d3 > 0.01)
    return (d1 > 0.01 and d2 > 0.01 and d3 > 0.01) or (d1 < -0.01 and d2 < -0.01 and d3 < -0.01)


def miter_stats(route, width: float) -> dict:
    """复算每个折点的斜接横向偏移与尖刺比。"""
    segs = []
    for i in range(len(route) - 1):
        dx = route[i + 1][0] - route[i][0]
        dy = route[i + 1][1] - route[i][1]
        ln = math.hypot(dx, dy)
        segs.append({"ux": dx / ln, "uy": dy / ln} if ln >= 8 else None)
    out = []
    for j, p in enumerate(route):
        s_pre = segs[j - 1] if j > 0 else None
        s_nxt = segs[j] if j + 1 < len(route) else None
        half = width / 2
        if s_pre and s_nxt:
            n1x, n1y = -s_pre["uy"], s_pre["ux"]
            n2x, n2y = -s_nxt["uy"], s_nxt["ux"]
            bx, by = n1x + n2x, n1y + n2y
            bl = math.hypot(bx, by)
            bx, by = (n1x, n1y) if bl < 1e-6 else (bx / bl, by / bl)
            cos_half = max(0.4, bx * n1x + by * n1y)
            half = width / 2 / cos_half
        out.append({"point": [round(p[0], 1), round(p[1], 1)], "half": round(half, 1),
                    "ratio_to_half_width": round(half / (width / 2), 3)})
    return {"corners": out, "max_ratio": max(o["ratio_to_half_width"] for o in out)}


def audit_one(name: str) -> dict:
    """审一张图：沿中心线与左右车道边线采样，统计覆盖情况。"""
    meta = json.loads((ART / f"{name}.json").read_text(encoding="utf-8"))
    route = meta["route"]
    width = ROAD_W
    tris = road_top_tris(ART / f"{name}.vmf")
    step = 4.0
    total = uncov = same_overlap = layered = 0
    uncov_pts, same_pts = [], []
    for i in range(len(route) - 1):
        ax, ay = route[i]
        bx, by = route[i + 1]
        seg_len = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / seg_len, (by - ay) / seg_len
        nx, ny = -uy, ux
        lanes = [0.0, (width / 2) - 6.0, -((width / 2) - 6.0)]
        n = max(1, int(seg_len / step))
        for k in range(n + 1):
            t = k / n
            cx, cy = ax + (bx - ax) * t, ay + (by - ay) * t
            for off in lanes:
                px, py = cx + nx * off, cy + ny * off
                total += 1
                hits = [zz for (a, b, c, zz) in tris if in_tri((px, py), a, b, c)]
                if not hits:
                    uncov += 1
                    if len(uncov_pts) < 12:
                        uncov_pts.append([round(px, 1), round(py, 1), f"seg{i}"])
                    continue
                hits.sort()
                if max(hits) - min(hits) > 10.0:
                    layered += 1
                if len(hits) >= 2 and any(abs(hits[j + 1] - hits[j]) <= 2.0 for j in range(len(hits) - 1)):
                    same_overlap += 1
                    if len(same_pts) < 8:
                        same_pts.append([round(px, 1), round(py, 1), [round(h, 1) for h in hits[:4]]])
    return {
        "top_triangles": len(tris),
        "samples": total,
        "uncovered": uncov,
        "uncovered_samples": uncov_pts,
        "same_plane_overlap": same_overlap,
        "same_plane_samples": same_pts,
        "layered_overlap": layered,
        "miter": miter_stats(route, width),
    }


def main() -> int:
    """新旧两代 wheat 三关逐张审计并输出 JSON。"""
    report = {}
    for tag in ("c1", "c2", "c3"):
        for gen, prefix in (("old_r337full", "all15_wheat_r337full"), ("new_r407w", "all15_wheat_r407w")):
            name = f"{prefix}_{tag}"
            if not (ART / f"{name}.vmf").exists():
                print("SKIP missing", name)
                continue
            r = audit_one(name)
            report[name] = r
            print("%s tris=%d samples=%d uncovered=%d same_overlap=%d layered=%d max_miter=%.3f"
                  % (name, r["top_triangles"], r["samples"], r["uncovered"],
                     r["same_plane_overlap"], r["layered_overlap"], r["miter"]["max_ratio"]))
            if r["uncovered_samples"]:
                print("  uncovered_head", r["uncovered_samples"][:3])
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT_JSON, OUT_JSON.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
