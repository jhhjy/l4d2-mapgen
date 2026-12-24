# -*- coding: utf-8 -*-
"""qprobe.py —— 离线几何探针（仓库内自包含版，替代已丢失的 D:\\L4D2_Work\\_r526\\qprobe\\qprobe.py）

用途：由 tool/gate.ps1 调用，为门禁提供与 mat.mjs 相互独立的第二把尺子：
  1) 材质面积占比（materials.visible.top10 / distinct）——与 mat.mjs 交叉校验（≤3pp）；
  2) 屋顶平证 roof.roof_flat_ratio = 面积(|nz|>0.7 的屋顶族面) / 屋顶族面总面积；
  3) doors 留空数组（门净宽以 .gen.stats.json 的 doorClearWidth 为权威，gate 有权威值时不再需要交叉校验）。

口径与 R535 修复后的 tool/cli/mat.mjs 完全一致（独立 Python 实现，用于交叉校验，不共享代码）：
  - 只认独立成 token 的 solid / side（不把实体键值 "solid" "6" 当 solid 块）；
  - 每个面在自身平面上起大方框，用同实体其它平面做半空间裁切 → 真实多边形 → Newell 面积；
  - 法线朝向用实体内点（各平面三点均值）统一指向实体外侧；
  - 可见面排除 TOOLS/*、skybox；水面（water/、ocean_*、water_*）不计入占比分母（仍算材质种类）。

用法：python tool/qprobe.py <x.vmf> --json <out.json>
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import defaultdict

EPS = 1e-3          # 共面判定容差（u），与 mat.mjs 一致
BIG = 1 << 16       # 起始方框半边长
ROOF_RX = re.compile(r"roof|shingle", re.I)
TOKEN_RX = re.compile(r"(?<=[\s{}])solid(?=[\s{}])")
SIDE_TOKEN_RX = re.compile(r"(?<=[\s{}])side(?=[\s{}])")


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l <= 0:
        return (0.0, 0.0, 0.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def newell(pts):
    """Newell 法：返回真实面积（非两倍）。"""
    m = len(pts)
    if m < 3:
        return 0.0
    ax = ay = az = 0.0
    for i in range(m):
        p = pts[i]
        q = pts[(i + 1) % m]
        ax += (p[1] - q[1]) * (p[2] + q[2])
        ay += (p[2] - q[2]) * (p[0] + q[0])
        az += (p[0] - q[0]) * (p[1] + q[1])
    return math.sqrt(ax * ax + ay * ay + az * az) / 2.0


def basis(nrm):
    """平面上的正交基：取与法线最不平行的轴做起点。"""
    ax = (1.0, 0.0, 0.0) if abs(nrm[0]) < 0.9 else (0.0, 1.0, 0.0)
    u = norm(cross(nrm, ax))
    v = norm(cross(nrm, u))
    return u, v


def clip_poly(poly, p0, n_out):
    """半空间裁切：保留 dot(x-p0, nOut) <= EPS 的部分（nOut 指向外侧）。"""
    res = []
    m = len(poly)
    for i in range(m):
        a = poly[i]
        b = poly[(i + 1) % m]
        da = dot(sub(a, p0), n_out) - EPS
        db = dot(sub(b, p0), n_out) - EPS
        ina = da <= 0.0
        inb = db <= 0.0
        if ina:
            res.append(a)
        if ina != inb:
            t = da / (da - db)
            res.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t))
    return res


def brace_block(text, open_idx):
    """open_idx 指向 '{'，返回配对 '}' 的下标；找不到返回 -1。"""
    depth = 0
    n = len(text)
    i = open_idx
    while i < n:
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


PLANE_RX = re.compile(r'"plane"\s*"([^"]*)"')
MAT_RX = re.compile(r'"material"\s+"([^"]+)"')
NUM_RX = re.compile(r"\(([^)]+)\)")


def parse_faces(text):
    """解析全部 solid 的 side，裁出真实多边形，产出 (material, normal, area) 列表。"""
    faces = []
    pos = 0
    n = len(text)
    bad_faces = 0
    while True:
        m = TOKEN_RX.search(text, pos)
        if not m:
            break
        j = text.find("{", m.end())
        if j < 0:
            break
        k = brace_block(text, j)
        if k < 0:
            break
        blk = text[j + 1:k]
        pos = k + 1

        # ---- 收块内所有 side ----
        sides = []
        sp = 0
        while True:
            sm = SIDE_TOKEN_RX.search(blk, sp)
            if not sm:
                break
            q = blk.find("{", sm.end())
            if q < 0:
                break
            r = brace_block(blk, q)
            if r < 0:
                break
            body = blk[q + 1:r]
            sp = r + 1
            pm = PLANE_RX.search(body)
            mm = MAT_RX.search(body)
            if not pm or not mm:
                continue
            nums = NUM_RX.findall(pm.group(1))
            if len(nums) < 3:
                continue
            try:
                pts = [tuple(float(x) for x in s.strip().split()) for s in nums[:3]]
            except ValueError:
                continue
            if any(len(p) != 3 or any(not math.isfinite(v) for v in p) for p in pts):
                continue
            sides.append((pts, mm.group(1)))
        if not sides:
            continue

        # ---- 实体内点 = 各 side 三个 plane 点均值 ----
        sx = sy = sz = 0.0
        for pts, _mat in sides:
            for p in pts:
                sx += p[0]; sy += p[1]; sz += p[2]
        cnt = len(sides) * 3
        inside = (sx / cnt, sy / cnt, sz / cnt)

        # ---- 每面求平面（法线统一朝外）----
        planes = []
        for pts, _mat in sides:
            p0 = pts[0]
            nrm = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
            if nrm == (0.0, 0.0, 0.0):
                planes.append(None)
                continue
            if dot(sub(inside, p0), nrm) > 0:
                nrm = (-nrm[0], -nrm[1], -nrm[2])
            planes.append((p0, nrm))

        # ---- 逐面裁真实多边形 ----
        for si, (pts, mat) in enumerate(sides):
            pl = planes[si]
            poly = None
            if pl is not None:
                p0, nrm = pl
                u, v = basis(nrm)
                c = p0
                poly = [
                    (c[0] - u[0] * BIG - v[0] * BIG, c[1] - u[1] * BIG - v[1] * BIG, c[2] - u[2] * BIG - v[2] * BIG),
                    (c[0] + u[0] * BIG - v[0] * BIG, c[1] + u[1] * BIG - v[1] * BIG, c[2] + u[2] * BIG - v[2] * BIG),
                    (c[0] + u[0] * BIG + v[0] * BIG, c[1] + u[1] * BIG + v[1] * BIG, c[2] + u[2] * BIG + v[2] * BIG),
                    (c[0] - u[0] * BIG + v[0] * BIG, c[1] - u[1] * BIG + v[1] * BIG, c[2] - u[2] * BIG + v[2] * BIG),
                ]
                for pj, other in enumerate(planes):
                    if pj == si or other is None:
                        continue
                    poly = clip_poly(poly, other[0], other[1])
                    if len(poly) < 3:
                        break
            area = newell(poly) if poly and len(poly) >= 3 else 0.0
            if not (area > 1e-6):
                c2 = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]))
                area = math.sqrt(c2[0] * c2[0] + c2[1] * c2[1] + c2[2] * c2[2])
                bad_faces += 1
            nrm2 = pl[1] if pl is not None else norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
            faces.append((mat, nrm2, area))
    return faces, bad_faces


def is_visible(mat):
    s = mat.lower()
    return not (s.startswith("tools/") or s.startswith("tools\\"))


def is_liquid(mat):
    """水面/海面不计入材质占比分母（仍计入材质种类）。
    【R619-M8】补充自研 coord2map/island_ocean 命名，与 mat.mjs 的 isLiquid 保持同一正则口径。"""
    s = mat.lower()
    return s.startswith("water/") or re.search(r"(^|/)(island[_-])?ocean([_-]|$)", s) is not None or re.search(r"(^|/)water[_-]", s) is not None


def main():
    args = sys.argv[1:]
    if not args:
        print("usage: python qprobe.py <x.vmf> [--json out.json]")
        sys.exit(2)
    vmf = args[0]
    out_json = None
    for i, a in enumerate(args):
        if a == "--json" and i + 1 < len(args):
            out_json = args[i + 1]
    with open(vmf, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    faces, bad_faces = parse_faces(text)

    # ---- 可见材质面积占比（排除工具面；水面不计入分母但仍计种类）----
    by_mat = defaultdict(float)
    total = 0.0
    for mat, _n, area in faces:
        if not is_visible(mat) or is_liquid(mat):
            continue
        total += area
        by_mat[mat] += area
    ranked = sorted(by_mat.items(), key=lambda kv: -kv[1])
    top10 = []
    for mat, area in ranked[:10]:
        top10.append({
            "material": mat,
            "area_u2": round(area, 2),
            "area_share_pct": round((area / total * 100.0) if total else 0.0, 2),
        })

    # ---- 屋顶平证：面积(|nz|>0.7 的屋顶族面) / 屋顶族面总面积 ----
    roof_total = 0.0
    roof_flat = 0.0
    roof_flat_faces = 0
    roof_face_count = 0
    roof_mats = defaultdict(float)
    for mat, n, area in faces:
        if not ROOF_RX.search(mat):
            continue
        roof_total += area
        roof_face_count += 1
        roof_mats[mat] += area
        if abs(n[2]) > 0.7:
            roof_flat += area
            roof_flat_faces += 1
    ratio = (roof_flat / roof_total) if roof_total > 0 else 0.0

    doc = {
        "vmf": vmf,
        "faces": len(faces),
        "fallback_faces": bad_faces,
        "materials": {
            "visible": {
                "total_area_u2": round(total, 2),
                "distinct": len(by_mat),
                "top10": top10,
            }
        },
        "roof": {
            "roof_flat_ratio": round(ratio, 6),
            "roof_faces_in_buildings_walkable": roof_flat_faces,
            "roof_faces_in_buildings_area_u2": round(roof_total, 2),
            "roof_flat_area_u2": round(roof_flat, 2),
            "roof_faces_total": roof_face_count,
            "roof_materials": sorted(roof_mats.keys()),
        },
        "doors": [],
    }
    if out_json:
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
    print(json.dumps({"faces": len(faces), "distinct": len(by_mat),
                      "roof_flat_ratio": doc["roof"]["roof_flat_ratio"],
                      "roof_faces": roof_face_count, "roof_flat_faces": roof_flat_faces},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()