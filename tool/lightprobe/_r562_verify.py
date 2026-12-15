# -*- coding: utf-8 -*-
"""R562 验收回读：
  A) 玻璃：696 面在**真实 UV 映射**下会看到贴图的哪一块 → 逐面采样算 luma 均值/标准差，
     再按面积加权，得到"窗区像素 std"的 pin34/pin35 对照（这是能离线算的唯一诚实估计）
  B) 屋面：284 面的 scale / 一格世界尺寸 / 一行瓦高度 / 轴与坡向夹角 / 面上可见行数
"""
import sys, math, re
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import qprobe as Q
from _vtf_io import read as vtf_read, lum

VMF = sys.argv[1] if len(sys.argv) > 1 else r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin39\golden_medium_wall_pin39.vmf"
GD = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map"

raw = open(VMF, "rb").read().decode("utf-8", "replace").lstrip("\ufeff")
AX = re.compile(r'"(u|v)axis"\s*"\[([^\]]+)\]\s*([-\d.eE+]+)"')
MAT = re.compile(r'"material"\s*"([^"]*)"')

def parse_ax(s):
    n = [float(x) for x in s.split()]
    return (n[0], n[1], n[2]), n[3], n[4]

glass, roof = [], []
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
        m = MAT.search(s["text"]).group(1)
        if m not in ("coord2map/window_glass_lit2", "coord2map/roof_shingle"):
            continue
        if planes[si] is None:
            continue
        poly = Q.face_polygon(planes, si)
        if len(poly) < 3:
            continue
        ax = {}
        for mm in AX.finditer(s["text"]):
            ax[mm.group(1)] = parse_ax(mm.group(2) + " " + mm.group(3))
        rec = {"n": planes[si][1], "poly": poly, "area": Q.newell_area(poly), "ax": ax}
        (glass if "window" in m else roof).append(rec)

print("== A) 玻璃窗口贴图采样（按真实 UV，pin35 的 696 面）==")
oldu, mo = vtf_read(GD + r"\window_glass_lit.vtf")
newu, mn = vtf_read(GD + r"\window_glass_lit2.vtf")
L_old, L_new = lum(oldu), lum(newu)

def face_stats(rec, L, N=512):
    """在面多边形上按 UV 采样，返回 (mean, std, 采样数)"""
    p = rec["poly"]
    (uax, ush, usc), (vax, vsh, vsc) = rec["ax"]["u"], rec["ax"]["v"]
    uv = []
    for q in p:
        tu = (Q.dot(q, uax) / usc + ush)
        tv = (Q.dot(q, vax) / vsc + vsh)
        uv.append((tu, tv))
    us = [t[0] for t in uv]; vs = [t[1] for t in uv]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    if u1 - u0 < 1 or v1 - v0 < 1:
        return None
    gu = np.linspace(u0, u1, 40)
    gv = np.linspace(v0, v1, 40)
    vals = []
    for s in gv:
        for t in gu:
            # 2D 点在多边形内（UV 空间，仿射保持包含关系）
            inside = False
            j = len(uv) - 1
            for i in range(len(uv)):
                xi, yi = uv[i]; xj, yj = uv[j]
                if ((yi > s) != (yj > s)) and (t < (xj - xi) * (s - yi) / (yj - yi + 1e-12) + xi):
                    inside = not inside
                j = i
            if inside:
                vals.append(L[int(s) % N, int(t) % N])
    if not vals:
        return None
    a = np.array(vals)
    return a.mean(), a.std(), len(a)

tot_a = 0.0
agg_o = agg_n = 0.0
so = sn = 0.0     # 面积加权的二阶矩
missing = 0
for r in glass:
    so_ = face_stats(r, L_old); sn_ = face_stats(r, L_new)
    if not so_ or not sn_:
        missing += 1; continue
    a = r["area"]; tot_a += a
    agg_o += a * so_[0]; agg_n += a * sn_[0]
    so += a * (so_[1] ** 2 + so_[0] ** 2)
    sn += a * (sn_[1] ** 2 + sn_[0] ** 2)
mo_, mn_ = agg_o / tot_a, agg_n / tot_a
sdo = math.sqrt(max(0, so / tot_a - mo_ ** 2))
sdn = math.sqrt(max(0, sn / tot_a - mn_ ** 2))
print("  面数 %d（采样失败 %d），总透视面积 %.0f u²" % (len(glass), missing, tot_a))
print("  旧贴图 window_glass_lit : 窗区 mean=%6.2f  std=%6.2f" % (mo_, sdo))
print("  新贴图 window_glass_lit2: 窗区 mean=%6.2f  std=%6.2f   （std ×%.2f，mean %+.1f%%）"
      % (mn_, sdn, sdn / sdo, 100 * (mn_ - mo_) / mo_))
lo, ln = L_old, L_new
print("  贴图整体：旧 %.1f/%.1f → 新 %.1f/%.1f（mean/std）" % (lo.mean(), lo.std(), ln.mean(), ln.std()))

print("\n== B) 屋面（coord2map/roof_shingle）==")
print("  面数 %d  面积 %.0f u²" % (len(roof), sum(r["area"] for r in roof)))
slope = [r for r in roof if 0.02 < r["n"][2] <= 0.999]
print("  斜面 %d 面（n.z 0.57~0.64）  竖/其它 %d 面" % (len(slope), len(roof) - len(slope)))
SCALE = slope[0]["ax"]["u"][2] if slope else 0
tile = SCALE * 512
print("  scale=%.4f → 一格 %.1f u = %.2f m；8 行/格 → 一行瓦 %.2f u = %.3f m"
      % (SCALE, tile, tile * 0.0254, tile / 8, tile / 8 * 0.0254))
for idx, r in enumerate(slope[:3] + slope[-1:]):
    n = r["n"]
    up = (0.0, 0.0, 1.0)
    h = Q.sub(up, tuple(n[k] * Q.dot(up, n) for k in range(3)))
    ups = Q.norm(h)
    d = r["ax"]["v"][0]
    dp = Q.sub(d, tuple(n[k] * Q.dot(d, n) for k in range(3)))
    ang = math.degrees(math.acos(max(-1, min(1, Q.dot(Q.norm(dp), ups)))))
    ang = min(ang, 180 - ang)
    # 面上沿坡向的边长 / 24u = 能看到的行数
    proj = [Q.dot(Q.sub(q, r["poly"][0]), ups) for q in r["poly"]]
    run = max(proj) - min(proj)
    print("  面 c=(%.0f,%.0f,%.0f) n=(%.2f,%.2f,%.2f) 坡向长 %.0f u → %.1f 行瓦（角差 %.1f°）"
          % (r["poly"][0][0], r["poly"][0][1], r["poly"][0][2], n[0], n[1], n[2], run, run / 24.0, ang))

