#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R535-9 P0：定位 D1 机位旁那栋"纯黑楼"，查它的立面到底是哪个材质、属于哪个容器

思路：截图 D1_f 机位在 (-1037.5,-1862.5,564)。把两版 VMF 里离该点 1600u 内、
带立面类材质（cinderwall / facade / brick / plaster）的 solid 全列出来，对比
材质名与所属实体（worldspawn 还是 func_detail）——这样能回答"两版同一栋楼
贴的是不是同一个材质"。
"""
import re
import sys

CAM = (-1037.5, -1862.5, 564.0)
R = 1600.0
WALL_HINT = ("cinderwall", "facade", "brick", "plaster", "stucco", "wall")


def blocks(text, kind):
    """按独立成行关键字切块，返回 (块体, 外层实体 classname)"""
    out = []
    # 先切 entity 块，拿到 classname；再在块内切 solid
    for m in re.finditer(r'(?m)^[ \t]*entity[ \t]*$', text):
        i = text.find("{", m.end())
        d, j = 0, i
        while j < len(text):
            if text[j] == "{":
                d += 1
            elif text[j] == "}":
                d -= 1
                if d == 0:
                    break
            j += 1
        blk = text[i:j + 1]
        cls = re.search(r'"classname"\s+"([^"]+)"', blk)
        out.append((cls.group(1) if cls else "?", blk))
    return out


def parse_solids(blk):
    res = []
    for m in re.finditer(r'(?m)^[ \t]*solid[ \t]*$', blk):
        i = blk.find("{", m.end())
        d, j = 0, i
        while j < len(blk):
            if blk[j] == "{":
                d += 1
            elif blk[j] == "}":
                d -= 1
                if d == 0:
                    break
            j += 1
        s = blk[i:j + 1]
        mats = [x.lower() for x in re.findall(r'"material"\s+"([^"]+)"', s)]
        pts = []
        for pm in re.finditer(r'"plane"\s*"([^"]*)"', s):
            for pt in re.findall(r'\(([^)]*)\)', pm.group(1)):
                try:
                    v = [float(t) for t in pt.split()]
                    if len(v) == 3:
                        pts.append(v)
                except Exception:
                    pass
        if not pts:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        res.append((mats, (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))))
    return res


def near(bmin, bmax, cam, r):
    # bbox 到点的近似距离
    dx = max(bmin[0] - cam[0], 0, cam[0] - bmax[0])
    dy = max(bmin[1] - cam[1], 0, cam[1] - bmax[1])
    dz = max(bmin[2] - cam[2], 0, cam[2] - bmax[2])
    return (dx * dx + dy * dy + dz * dz) ** 0.5 <= r


def main():
    for label, path in (
        ("A 楔形基线", r"D:\L4D2_Work\_r526\pending\_r533_medium\golden_medium.vmf"),
        ("B 位移面首图", r"D:\L4D2_Work\_r526\pending\_r534_medium\golden_medium.vmf"),
    ):
        text = open(path, "rb").read().decode("utf-8", "replace").lstrip("\ufeff")
        # worldspawn 块
        rows = []
        for cls, blk in blocks(text, "entity"):
            for mats, bmin, bmax in parse_solids(blk):
                hit = [m for m in mats if any(h in m for h in WALL_HINT)]
                if not hit:
                    continue
                if not near(bmin, bmax, CAM, R):
                    continue
                vol = (bmax[0] - bmin[0]) * (bmax[1] - bmin[1]) * (bmax[2] - bmin[2])
                rows.append((vol, cls, sorted(set(hit))[:3], bmin, bmax))
        rows.sort(reverse=True)
        print(f"===== {label}：D1 机位 {R:.0f}u 内带立面材质的 solid（按体积降序前 12）")
        for vol, cls, mats, bmin, bmax in rows[:12]:
            print(f"  {cls:<14} {str(mats):<46} "
                  f"x[{bmin[0]:.0f},{bmax[0]:.0f}] y[{bmin[1]:.0f},{bmax[1]:.0f}] z[{bmin[2]:.0f},{bmax[2]:.0f}]")
        print(f"  合计 {len(rows)} 个\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())