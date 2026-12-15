# -*- coding: utf-8 -*-
"""R562 第二批取证：
  A) coord2map/roof 全部 284 面的法线/面积/UV scale 分桶
  B) 全图"朝上的面"(n.z>0.9) 按材质统计 —— 看屋顶面到底是谁
"""
import sys, math, re
from collections import Counter, defaultdict
sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q

VMF = sys.argv[1]
raw = open(VMF, "rb").read().decode("utf-8", "replace").lstrip("\ufeff")
AX = re.compile(r'"(u|v)axis"\s*"\[([^\]]+)\]\s*([-\d.eE+]+)"')
MAT = re.compile(r'"material"\s*"([^"]*)"')

up_mat = defaultdict(lambda: [0, 0.0])      # 材质 → [面数, 面积]
roof_rows = []
for (s0, ob, cb) in Q.blocks(raw, "solid"):
    blk = raw[ob:cb + 1]
    sides = []
    for (t0, a, b) in Q.sub_blocks(blk, "side"):
        t = blk[a:b + 1]
        pts = Q.plane_points(t)
        if pts:
            sides.append({"pts": pts, "text": t})
    if not sides:
        continue
    planes = Q.solid_planes(sides)
    for si, s in enumerate(sides):
        if planes[si] is None:
            continue
        n = planes[si][1]
        poly = Q.face_polygon(planes, si)
        if len(poly) < 3:
            continue
        area = Q.newell_area(poly)
        mat = MAT.search(s["text"]).group(1)
        if n[2] > 0.9:
            e = up_mat[mat]; e[0] += 1; e[1] += area
        if mat == "coord2map/roof":
            sc = []
            for m in AX.finditer(s["text"]):
                sc.append(float(m.group(3)))
            roof_rows.append((n, area, tuple(sc), tuple(round(p[2]) for p in poly)[:2]))

print("== 朝上大面(n.z>0.9) 按材质（面数 / 面积 u2）==")
for m, (c, a) in sorted(up_mat.items(), key=lambda kv: -kv[1][1])[:12]:
    print("  %-42s %5d 面  %12.0f u2  (%.1f m2)" % (m, c, a, a * 0.0254 ** 2))

print("\n== coord2map/roof 法线分桶 ==")
buckets = Counter()
for n, area, sc, zs in roof_rows:
    key = (round(n[0], 1), round(n[1], 1), round(n[2], 1), sc)
    buckets[key] += 1
for k, c in buckets.most_common(20):
    print("  n=(%5.1f,%5.1f,%5.1f) scale=%s  %3d 面" % (k[0], k[1], k[2], k[3], c))
print("  合计 %d 面" % len(roof_rows))
