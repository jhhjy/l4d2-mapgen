# -*- coding: utf-8 -*-
"""R554 前置：把全图"可走水平面"按材质与高度分层列出，用于确定道路/人行道材质集与 z 带。

用法: python tool/lightprobe/_r554_walkable_audit.py <vmf>
"""
import math
import re
import sys
from collections import Counter, defaultdict

VMF = sys.argv[1]
buf = open(VMF, "rb").read()
SIDE_RE = re.compile(rb'(?m)^[ \t]*side[ \t]*\r?\n[ \t]*\{')
MAT_RE = re.compile(rb'"material"\s+"([^"]*)"')
PLANE_RE = re.compile(rb'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"')


def match_brace(b, s):
    lvl, i = 0, s
    while i < len(b):
        c = b[i:i + 1]
        if c == b"{":
            lvl += 1
        elif c == b"}":
            lvl -= 1
            if lvl == 0:
                return i
        i += 1
    raise RuntimeError("unbalanced")


per_mat = defaultdict(lambda: {"n": 0, "zmin": 1e9, "zmax": -1e9, "area": 0.0})
pos = 0
n_face = 0
while True:
    m = SIDE_RE.search(buf, pos)
    if not m:
        break
    lb = buf.index(b"{", m.start())
    rb = match_brace(buf, lb)
    body = buf[lb:rb + 1]
    pos = rb + 1
    mm = MAT_RE.search(body)
    pm = PLANE_RE.search(body)
    if not mm or not pm:
        continue
    n_face += 1
    v = [float(x) for x in pm.groups()]
    p1, p2, p3 = v[0:3], v[3:6], v[6:9]
    u = [p2[i] - p1[i] for i in range(3)]
    w = [p3[i] - p1[i] for i in range(3)]
    n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
    ln = math.sqrt(sum(c * c for c in n)) or 1
    nz = n[2] / ln
    if nz < 0.9:          # 只看朝上的水平面
        continue
    mat = mm.group(1).decode()
    zc = p1[2]
    # 面片近似面积：用三个点的三角形面积 ×2（VMF 的 plane 三点不一定是面顶点，只作量级参考）
    ax = math.sqrt(sum((p2[i] - p1[i]) ** 2 for i in range(3)))
    bx = math.sqrt(sum((p3[i] - p1[i]) ** 2 for i in range(3)))
    ang = 0.0
    try:
        cosang = sum((p2[i] - p1[i]) * (p3[i] - p1[i]) for i in range(3)) / (ax * bx)
        ang = math.acos(max(-1.0, min(1.0, cosang)))
    except ZeroDivisionError:
        pass
    area = 0.5 * ax * bx * math.sin(ang)
    d = per_mat[mat]
    d["n"] += 1
    d["zmin"] = min(d["zmin"], zc)
    d["zmax"] = max(d["zmax"], zc)
    d["area"] += area

print("face 总数:", n_face)
print("\n朝上水平面按材质统计（面数 / z 范围 / 三点三角形面积和）:")
for mat in sorted(per_mat, key=lambda x: -per_mat[x]["n"]):
    d = per_mat[mat]
    print("  %-40s n=%-5d z=%7.0f..%7.0f  tri_area=%10.0f"
          % (mat, d["n"], d["zmin"], d["zmax"], d["area"]))