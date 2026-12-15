# -*- coding: utf-8 -*-
"""收尾审计：哪些材质还在 scale=1.0 / 0.5，以及 brick 那 160 面 0.5 是什么。"""
import math
import re
import sys
from collections import Counter, defaultdict

VMF = sys.argv[1]
buf = open(VMF, "rb").read()
SIDE_RE = re.compile(rb'(?m)^[ \t]*side[ \t]*\r?\n[ \t]*\{')
AXIS_RE = re.compile(rb'"(uaxis|vaxis)"\s+"\[[-\d.]+ [-\d.]+ [-\d.]+ [-\d.]+\]\s+([-\d.]+)"')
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


per_mat = defaultdict(Counter)
brick05 = []
pos = 0
while True:
    m = SIDE_RE.search(buf, pos)
    if not m:
        break
    lb = buf.index(b"{", m.start())
    rb = match_brace(buf, lb)
    body = buf[lb:rb + 1]
    pos = rb + 1
    mm = MAT_RE.search(body)
    if not mm:
        continue
    mat = mm.group(1).decode()
    ax = AXIS_RE.findall(body)
    combo = tuple(sorted(g[1].decode() for g in ax))
    per_mat[mat][combo] += 1

    if mat == "coord2map/brick" and combo == ("0.5", "0.5"):
        pm = PLANE_RE.search(body)
        if pm:
            v = [float(x) for x in pm.groups()]
            p1, p2, p3 = v[0:3], v[3:6], v[6:9]
            u = [p2[i] - p1[i] for i in range(3)]
            w = [p3[i] - p1[i] for i in range(3)]
            n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
            ln = math.sqrt(sum(c * c for c in n)) or 1
            nz = abs(n[2] / ln)
            ctr = [(p1[i] + p2[i] + p3[i]) / 3 for i in range(3)]
            brick05.append((nz, ctr, buf.count(b"\n", 0, m.start()) + 1))

print("文件:", VMF)
print("\n按材质统计 (u,v) scale 组合：")
for mat in sorted(per_mat, key=lambda x: -sum(per_mat[x].values())):
    tot = sum(per_mat[mat].values())
    if tot < 50:
        continue
    print("  %-28s 面=%-5d %s" % (mat, tot, dict(per_mat[mat])))

print("\nbrick 里 scale=0.5 的 %d 面明细（前 15）：" % len(brick05))
for nz, ctr, line in brick05[:15]:
    kind = "竖直" if nz < 0.3 else ("水平" if nz > 0.7 else "斜面")
    print("  行%-8d %-4s 中心=(%8.0f,%8.0f,%7.0f)" % (line, kind, ctr[0], ctr[1], ctr[2]))
if brick05:
    zs = sorted(c[2][2] for c in brick05)
    ks = Counter("竖直" if n[0] < 0.3 else ("水平" if n[0] > 0.7 else "斜面") for n in brick05)
    print("  朝向分布:", dict(ks), " z 范围 %.0f..%.0f" % (zs[0], zs[-1]))