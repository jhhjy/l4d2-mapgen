# -*- coding: utf-8 -*-
"""R545：把 brick / facade_concrete / roof 的 UV scale 分布摸清（按材质、按竖直/水平面统计）。

同时算两种约定下"一格贴图覆盖多少世界单位"，供裁定：
  约定A（VBSP 实际实现）：texel = dot(pos, axis) * scale  →  一格 = 贴图边长 / scale
  约定B（乘法）：                      一格 = 贴图边长 * scale
用法: python tool/lightprobe/_r545_uv_audit.py <vmf>
"""
import math
import re
import sys
from collections import defaultdict

FACE_RE = re.compile(rb'(?m)^[ \t]*side[ \t]*\r?\n[ \t]*\{')
SIZE = {"coord2map/brick": (256, 256), "coord2map/facade_concrete": (256, 256),
        "coord2map/roof": (512, 512), "concrete/cinderwall02": (256, 256)}


def match_brace(buf, start):
    lvl, i = 0, start
    while i < len(buf):
        c = buf[i:i + 1]
        if c == b"{":
            lvl += 1
        elif c == b"}":
            lvl -= 1
            if lvl == 0:
                return i
        i += 1
    raise RuntimeError("花括号不配对")


def main():
    vmf = sys.argv[1]
    buf = open(vmf, "rb").read()
    print("文件:", vmf)

    stats = defaultdict(lambda: defaultdict(int))   # 材质 -> (朝向, scale) -> 面数
    pos = 0
    total = 0
    while True:
        m = FACE_RE.search(buf, pos)
        if not m:
            break
        lb = buf.index(b"{", m.start())
        rb = match_brace(buf, lb)
        body = buf[lb:rb + 1]
        pos = rb + 1
        mm = re.search(rb'"material"\s+"([^"]*)"', body)
        if not mm:
            continue
        mat = mm.group(1).decode()
        if mat not in SIZE:
            continue
        total += 1
        # 法线朝向：取 plane 三点算法线，判断主轴
        pm = re.search(rb'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"', body)
        vert = "?"
        if pm:
            v = [float(x) for x in pm.groups()]
            p1, p2, p3 = v[0:3], v[3:6], v[6:9]
            u = [p2[i] - p1[i] for i in range(3)]
            w = [p3[i] - p1[i] for i in range(3)]
            n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
            ln = math.sqrt(sum(c * c for c in n)) or 1
            n = [abs(c / ln) for c in n]
            if n[2] > 0.7:
                vert = "水平(朝上/下)"
            elif max(n[0], n[1]) > 0.7:
                vert = "竖直(墙面)"
            else:
                vert = "斜面"
        sc = re.findall(rb'"uaxis"\s+"\[[-\d.]+ [-\d.]+ [-\d.]+ ([-\d.eE+]+)\]\s+([-\d.]+)"', body)
        ifsc = sc[0][0].decode() if sc else "?"
        stats[mat][(vert, ifsc)] += 1

    print("目标材质面总数:", total)
    for mat in sorted(stats):
        w, h = SIZE[mat]
        print("\n== %s（贴图 %d×%d）==" % (mat, w, h))
        rows = sorted(stats[mat].items(), key=lambda x: -x[1])
        for (vert, s), c in rows:
            try:
                f = float(s)
                a = w / f if f else float("inf")
                b = w * f
                print("  %-14s scale=%-8s 面数=%-5d 一格(约定A 边长/scale)=%8.1fu   一格(约定B 边长×scale)=%8.1fu"
                      % (vert, s, c, a, b))
            except ValueError:
                print("  %-14s scale=%-8s 面数=%-5d" % (vert, s, c))


if __name__ == "__main__":
    main()