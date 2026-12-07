# -*- coding: utf-8 -*-
"""r451_cut_holes.py —— 通用版「电梯竖井切洞」后处理。

与 R449 一次性脚本的区别：井位不再写死，直接从 VMF 里 func_elevator 的
origin 键读取（生成器 R451 起已保证写出 origin）；洞口半宽、z 范围也可配。

用法：
    python tool/r451_cut_holes.py --in <src.vmf> --out <dst.vmf> [--half 80]

只处理 world 下的水平凸棱柱（楼板/踏步），把落在 160×160 洞口内的部分
裁掉；2D 投影完全在洞内的刷体整块删除。不改实体、不碰 func_elevator。
"""
from __future__ import annotations

import argparse
import math
import re
from pathlib import Path


def brace_end(lines: list[str], start: int) -> int:
    """从含 '{' 的行开始，返回与之配对的 '}' 行号。"""
    depth = 0
    for i in range(start, len(lines)):
        depth += lines[i].count("{") - lines[i].count("}")
        if depth == 0 and i > start:
            return i
    raise RuntimeError("花括号不配对")


def parse_solid(lines: list[str], a: int, b: int):
    """解析 solid 块：返回(平面列表, 包围盒)。平面用 (法线, d, 顶点) 表示。"""
    planes = []
    for ln in lines[a : b + 1]:
        m = re.match(r'\s*"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"', ln)
        if not m:
            continue
        p = [[float(v) for v in g.split()] for g in m.groups()]
        u = [p[1][k] - p[0][k] for k in range(3)]
        v = [p[2][k] - p[0][k] for k in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        ln2 = math.sqrt(sum(c * c for c in n))
        if ln2 < 1e-9:
            continue
        n = [c / ln2 for c in n]
        d = sum(n[k] * p[0][k] for k in range(3))
        planes.append((n, d, p))
    xs = [pt[0] for _, _, p in planes for pt in p]
    ys = [pt[1] for _, _, p in planes for pt in p]
    zs = [pt[2] for _, _, p in planes for pt in p]
    return planes, (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def poly_from_prism(planes):
    """把竖直侧平面 + 上下平面还原成 2D 凸多边形（按极角排序）。"""
    vert = [(n, d) for n, d, _ in planes if abs(n[2]) < 0.01]
    has_top = any(n[2] > 0.99 for n, _, _ in planes)
    has_bot = any(n[2] < -0.99 for n, _, _ in planes)
    if len(vert) < 3 or not has_top or not has_bot:
        return None
    pts = []
    for i in range(len(vert)):
        n1, d1 = vert[i]
        for j in range(i + 1, len(vert)):
            n2, d2 = vert[j]
            det = n1[0] * n2[1] - n1[1] * n2[0]
            if abs(det) < 1e-9:
                continue
            x = (d1 * n2[1] - d2 * n1[1]) / det
            y = (n1[0] * d2 - n2[0] * d1) / det
            if all(n[0] * x + n[1] * y - d >= -1e-4 for n, d in vert):
                pts.append((x, y))
    uniq = []
    for p in pts:
        if not any(abs(p[0] - q[0]) < 0.01 and abs(p[1] - q[1]) < 0.01 for q in uniq):
            uniq.append(p)
    if len(uniq) < 3:
        return None
    cx = sum(p[0] for p in uniq) / len(uniq)
    cy = sum(p[1] for p in uniq) / len(uniq)
    uniq.sort(key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
    return uniq


def clip(poly, a, b, c):
    """Sutherland-Hodgman：保留 a*x + b*y <= c 的部分。"""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp = a * p[0] + b * p[1] - c
        fq = a * q[0] + b * q[1] - c
        if fp <= 1e-6:
            out.append(p)
        if (fp < -1e-6 < fq) or (fq < -1e-6 < fp):
            t = fp / (fp - fq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def fmt(v: float) -> str:
    """VMF 数字格式：最多三位小数、去掉尾零。"""
    return f"{v:.3f}".rstrip("0").rstrip(".")


SIDE_TMPL = [
    "\t\tside", "\t\t{", '\t\t\t"id" "<ID>"',
    '\t\t\t"plane" "<PLANE>"',
    '\t\t\t"material" "<MAT>"',
    '\t\t\t"uaxis" "[1 0 0 0] 0.25"',
    '\t\t\t"vaxis" "[0 -1 0 0] 0.25"',
    '\t\t\t"rotation" "0"',
    '\t\t\t"lightmapscale" "16"',
    '\t\t\t"smoothing_groups" "0"',
    "\t\t}",
]


def brush_lines(poly, z0: float, z1: float, nid: int, mat: str):
    """把一个 2D 凸多边形拉伸成 VMF 刷体文本（每个 side 独立 id）。"""
    out = ["solid", "{"]
    for i in range(len(poly)):
        p1, p2 = poly[i], poly[(i + 1) % len(poly)]
        plane = (
            f"({fmt(p2[0])} {fmt(p2[1])} {fmt(z0)}) "
            f"({fmt(p1[0])} {fmt(p1[1])} {fmt(z0)}) "
            f"({fmt(p1[0])} {fmt(p1[1])} {fmt(z1)})"
        )
        for t in SIDE_TMPL:
            out.append(t.replace("<ID>", str(nid)).replace("<PLANE>", plane).replace("<MAT>", mat))
        nid += 1
    for z, sign in ((z1, 1), (z0, -1)):
        p0, p1, p2 = poly[0], poly[1], poly[2]
        if sign > 0:
            p1, p2 = p2, p1
        plane = (
            f"({fmt(p0[0])} {fmt(p0[1])} {fmt(z)}) "
            f"({fmt(p1[0])} {fmt(p1[1])} {fmt(z)}) "
            f"({fmt(p2[0])} {fmt(p2[1])} {fmt(z)})"
        )
        for t in SIDE_TMPL:
            out.append(t.replace("<ID>", str(nid)).replace("<PLANE>", plane).replace("<MAT>", mat))
        nid += 1
    out.append("}")
    return out, nid


def elevator_origin(text: str) -> tuple[float, float, float]:
    """从 func_elevator 实体读 origin（生成器 R451 起保证存在）。"""
    idx = text.index('"classname" "func_elevator"')
    seg = text[idx : idx + 600]
    m = re.search(r'"origin" "([-\d.]+) ([-\d.]+) ([-\d.]+)"', seg)
    if not m:
        raise SystemExit("func_elevator 没有 origin 键，拒绝切洞（先让生成器补 origin）")
    return float(m.group(1)), float(m.group(2)), float(m.group(3))


def main() -> int:
    """命令行入口：切洞并写盘，打印统计供台账引用。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", dest="dst", required=True)
    ap.add_argument("--half", type=float, default=80.0, help="洞口半宽，默认 80（160×160）")
    args = ap.parse_args()

    src, dst = Path(args.src), Path(args.dst)
    raw = src.read_bytes()
    text = raw.decode("utf-8")
    lines = text.split("\n")

    cx, cy, cz = elevator_origin(text)
    half = args.half
    hx0, hx1 = cx - half, cx + half
    hy0, hy1 = cy - half, cy + half
    # 只切轿厢运动区间内部，保留底面与顶面各自所在的楼板
    zcut0, zcut1 = cz + 1.0, None
    top_m = re.search(r'"top" "[-\d.]+ [-\d.]+ ([-\d.]+)"', text[text.index('"classname" "func_elevator"') :][:600])
    top_z = float(top_m.group(1)) if top_m else cz
    zcut1 = top_z - 1.0

    max_id = max(int(m.group(1)) for m in re.finditer(r'"id" "(\d+)"', text))
    next_id = max_id + 1

    world_start = next(i for i, ln in enumerate(lines) if ln.strip() == "world")
    w_end = brace_end(lines, world_start)
    solids = []
    i = world_start
    while i < w_end:
        if lines[i].strip() == "solid":
            e = brace_end(lines, i)
            solids.append((i, e))
            i = e + 1
        else:
            i += 1

    cuts, skipped = [], []
    for a, b in solids:
        planes, bb = parse_solid(lines, a, b)
        if bb[5] <= zcut0 or bb[4] >= zcut1:
            continue
        if bb[1] < hx0 or bb[0] > hx1 or bb[3] < hy0 or bb[2] > hy1:
            continue
        if bb[5] - bb[4] > 200:
            skipped.append((a + 1, bb, "非水平板"))
            continue
        poly = poly_from_prism(planes)
        if not poly:
            skipped.append((a + 1, bb, "无法重建凸多边形"))
            continue
        left = clip(poly, 1, 0, hx0)
        right = clip(poly, -1, 0, -hx1)
        mid = clip(clip(poly, -1, 0, -hx0), 1, 0, hx1)
        bottom = clip(mid, 0, 1, hy0)
        top = clip(mid, 0, -1, -hy1)
        regions = []
        for piece in (left, right, bottom, top):
            if len(piece) >= 3:
                area = 0.0
                for k in range(len(piece)):
                    x1, y1 = piece[k]
                    x2, y2 = piece[(k + 1) % len(piece)]
                    area += x1 * y2 - x2 * y1
                if abs(area) > 2.0:
                    regions.append(piece)
        if not regions:
            if bb[0] >= hx0 and bb[1] <= hx1 and bb[2] >= hy0 and bb[3] <= hy1:
                cuts.append((a, b, []))  # 整块删除
            continue
        block = []
        m0 = re.search(r'"material" "([^"]+)"', "\n".join(lines[a : b + 1]))
        mat = m0.group(1) if m0 else "TOOLS/TOOLSNODRAW"
        for piece in regions:
            bl, next_id = brush_lines(piece, bb[4], bb[5], next_id, mat)
            block += bl
        cuts.append((a, b, block))

    for a, b, block in sorted(cuts, key=lambda t: -t[0]):
        lines[a : b + 1] = block

    text2 = "\n".join(lines)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with open(dst, "w", encoding="utf-8", newline="") as fh:
        fh.write(text2)
    print(f"elevator origin=({cx},{cy},{cz}) 洞口={fmt(half*2)}×{fmt(half*2)} z=({zcut0},{zcut1})")
    print(f"待切={len(cuts)} 跳过={len(skipped)} solid块 {text.count('solid\n{')} -> {text2.count('solid\n{')}")
    print(f"写盘 {dst} {dst.stat().st_size} B（原 {len(raw)} B，Δ {dst.stat().st_size - len(raw)} B）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
