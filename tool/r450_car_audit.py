# -*- coding: utf-8 -*-
"""r450_car_audit.py —— 只读审计 func_elevator 轿厢自身的刷体与门洞朝向。

为什么要它：切洞后轿厢能升降，但楼层洞口没有护栏与登乘门槛。
做几何前必须先知道轿厢四壁哪一侧有门洞，否则护栏会挡门或围死轿厢。

输出：
  * 轿厢实体的所有 solid 块数；
  * 每个 solid 的包围盒与所属侧（-x/+x/-y/+y/顶/底/内部）；
  * 四侧在 z=540..556 的覆盖区间，找出缺口（门洞）。

用法：python tool/r450_car_audit.py <vmf>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

PLANE_RE = re.compile(r'"plane" "\(([-\d\.]+) ([-\d\.]+) ([-\d\.]+)\) \(([-\d\.]+) ([-\d\.]+) ([-\d\.]+)\) \(([-\d\.]+) ([-\d\.]+) ([-\d\.]+)\)"')
ID_RE = re.compile(r'"id" "(\d+)"')


def blocks(text: str, tag: str):
    """按大括号配对切出所有 `<tag>` 块（允许缩进，返回起止下标）。"""
    pos = 0
    out = []
    pat = re.compile(r"(?m)^\s*" + tag + r"\s*$")
    while True:
        m = pat.search(text, pos)
        if not m:
            break
        j = text.find("{", m.end())
        depth = 0
        k = j
        while k < len(text):
            if text[k] == "{":
                depth += 1
            elif text[k] == "}":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        out.append((m.start(), k + 1))
        pos = k + 1
    return out


def solid_boxes(entity_text: str):
    """返回该实体块内每个 solid 的 (id, bbox, 法线列表)。"""
    rows = []
    for a, b in blocks(entity_text, "solid"):
        chunk = entity_text[a:b]
        mids = ID_RE.findall(chunk)
        pts = []
        norms = []
        for m in PLANE_RE.finditer(chunk):
            v = [float(x) for x in m.groups()]
            p1, p2, p3 = v[0:3], v[3:6], v[6:9]
            pts += [p1, p2, p3]
            # 法线 = (p2-p1) x (p3-p1)，归一化
            ux, uy, uz = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
            wx, wy, wz = p3[0] - p1[0], p3[1] - p1[1], p3[2] - p1[2]
            nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
            ln = (nx * nx + ny * ny + nz * nz) ** 0.5 or 1.0
            norms.append((nx / ln, ny / ln, nz / ln))
        if not pts:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        rows.append((mids[0] if mids else "?", (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)), norms))
    return rows


def main() -> int:
    """打印轿厢刷体分类与四侧覆盖。"""
    vmf = Path(sys.argv[1])
    text = vmf.read_text(encoding="utf-8", errors="ignore")

    ent = None
    for a, b in blocks(text, "entity"):
        chunk = text[a:b]
        if '"classname" "func_elevator"' in chunk:
            ent = chunk
            break
    if ent is None:
        print("找不到 func_elevator")
        return 2

    rows = solid_boxes(ent)
    print(f"func_elevator solid 数：{len(rows)}")
    for sid, bb, norms in rows:
        x0, x1, y0, y1, z0, z1 = bb
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        side = "内部"
        if x1 - x0 < 2:
            side = f"墙面 x={x0:.1f}"
        elif y1 - y0 < 2:
            side = f"墙面 y={y0:.1f}"
        elif z1 - z0 < 2:
            side = f"平面 z={z0:.1f}"
        print(f"  id={sid} bbox=({x0:.1f},{y0:.1f},{z0:.1f})-({x1:.1f},{y1:.1f},{z1:.1f}) 尺寸=({x1-x0:.1f},{y1-y0:.1f},{z1-z0:.1f}) {side}")

    # 统计四面墙：按面法线朝内/朝外不区分，直接看哪个方向上存在薄墙
    CAR_X0, CAR_X1 = -2649.73, -2521.73
    CAR_Y0, CAR_Y1 = -1970.91, -1842.91
    wall_x = sorted({round((r[1][0] + r[1][1]) / 2, 1) for r in rows if r[1][1] - r[1][0] < 2})
    wall_y = sorted({round((r[1][2] + r[1][3]) / 2, 1) for r in rows if r[1][3] - r[1][2] < 2})
    print(f"竖直薄墙 x 位置：{wall_x}")
    print(f"竖直薄墙 y 位置：{wall_y}")
    print(f"轿厢范围 x[{CAR_X0},{CAR_X1}] y[{CAR_Y0},{CAR_Y1}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
