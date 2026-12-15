# -*- coding: utf-8 -*-
"""R562-1 参数扫描：在"整体均值锁定 154.5"的前提下，找让**窗区 std 最大**的格型配比。
评价口径与验收一致：696 面按真实 UV 采样后的面积加权 std（不是贴图自身 std）。
"""
import sys, math, re
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import qprobe as Q
from _vtf_io import lum

VMF = sys.argv[1] if len(sys.argv) > 1 else r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin39\golden_medium_wall_pin39.vmf"
raw = open(VMF, "rb").read().decode("utf-8", "replace").lstrip("\ufeff")
AX = re.compile(r'"(u|v)axis"\s*"\[([^\]]+)\]\s*([-\d.eE+]+)"')
MAT = re.compile(r'"material"\s*"([^"]*)"')

faces = []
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
        if "window_glass_lit2" not in s["text"] or planes[si] is None:
            continue
        poly = Q.face_polygon(planes, si)
        if len(poly) < 3:
            continue
        ax = {}
        for mm in AX.finditer(s["text"]):
            n = [float(x) for x in (mm.group(2) + " " + mm.group(3)).split()]
            ax[mm.group(1)] = ((n[0], n[1], n[2]), n[3], n[4])
        uv = [((Q.dot(q, ax["u"][0]) / ax["u"][2] + ax["u"][1]),
               (Q.dot(q, ax["v"][0]) / ax["v"][2] + ax["v"][1])) for q in poly]
        us = [t[0] for t in uv]; vs = [t[1] for t in uv]
        if max(us) - min(us) < 1 or max(vs) - min(vs) < 1:
            continue
        gu = np.linspace(min(us), max(us), 24)
        gv = np.linspace(min(vs), max(vs), 24)
        pts = []
        for sv in gv:
            for tu in gu:
                inside = False
                j = len(uv) - 1
                for i in range(len(uv)):
                    xi, yi = uv[i]; xj, yj = uv[j]
                    if ((yi > sv) != (yj > sv)) and (tu < (xj - xi) * (sv - yi) / (yj - yi + 1e-12) + xi):
                        inside = not inside
                    j = i
                if inside:
                    pts.append((int(sv) % 512, int(tu) % 512))
        if pts:
            faces.append((Q.newell_area(poly), np.array(pts)))
print("窗面 %d 个，采样点 %d" % (len(faces), sum(len(p) for _, p in faces)))

def proxy(L):
    ta = 0.0; s1 = 0.0; s2 = 0.0
    for area, pts in faces:
        v = L[pts[:, 0], pts[:, 1]].astype(np.float64)
        ta += area
        s1 += area * v.mean()
        s2 += area * (v.var() + v.mean() ** 2)
    m = s1 / ta
    return m, math.sqrt(max(0.0, s2 / ta - m * m))

