# -*- coding: utf-8 -*-
"""R562 取证：窗玻璃面 / 屋面面的 UV 现状（只读 pin34，不改任何文件）。

输出：
  1) 材质面数直方图（前 20）
  2) window_glass / window_glass_lit：面数、实体数、UV scale 分布、轴向量分布、世界包围盒
  3) coord2map/roof：斜面/平面计数、贴图 v 轴与坡向夹角分布、一格贴图的世界尺寸
"""
import sys, math, re
from collections import Counter
sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q

VMF = sys.argv[1] if len(sys.argv) > 1 else r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin34\golden_medium_wall_pin34.vmf"
raw = open(VMF, "rb").read().decode("utf-8", "replace").lstrip("\ufeff")

AX = re.compile(r'"(u|v)axis"\s*"\[([^\]]+)\]\s*([-\d.eE+]+)"')
MAT = re.compile(r'"material"\s*"([^"]*)"')
LM = re.compile(r'"lightmapscale"\s*"([^"]*)"')
ID = re.compile(r'\bid"\s*"([^"]*)"')

def parse_axis(s):
    nums = [float(x) for x in s.split()]
    return (nums[0], nums[1], nums[2]), nums[3], nums[4]   # 方向, shift, scale

mat_hist = Counter()
glass = []   # dict
roof = []
solid_count = 0
side_count = 0

for (s0, ob, cb) in Q.blocks(raw, "solid"):
    blk = raw[ob:cb + 1]
    solid_count += 1
    sides = []
    for (t0, a, b) in Q.sub_blocks(blk, "side"):
        sblk = blk[a:b + 1]
        pts = Q.plane_points(sblk)
        if not pts:
            continue
        sides.append({"pts": pts, "text": sblk})
    if not sides:
        continue
    planes = Q.solid_planes(sides)
    for si, s in enumerate(sides):
        side_count += 1
        t = s["text"]
        mat = MAT.search(t).group(1)
        mat_hist[mat] += 1
        if mat not in ("coord2map/roof", "coord2map/window_glass", "coord2map/window_glass_lit"):
            continue
        poly = Q.face_polygon(planes, si)
        if len(poly) < 3 or planes[si] is None:
            continue
        n = planes[si][1]
        area = Q.newell_area(poly)
        cx = sum(p[0] for p in poly) / len(poly)
        cy = sum(p[1] for p in poly) / len(poly)
        cz = sum(p[2] for p in poly) / len(poly)
        axes = {}
        for m in AX.finditer(t):
            d, sh, sc = parse_axis(m.group(2) + " " + m.group(3))
            axes[m.group(1)] = (d, sh, sc)
        rec = {"mat": mat, "n": n, "area": area, "c": (cx, cy, cz), "ax": axes,
               "lm": LM.search(t).group(1) if LM.search(t) else "?",
               "sid": s0}
        if mat == "coord2map/roof":
            roof.append(rec)
        else:
            glass.append(rec)

print("solid=%d side=%d" % (solid_count, side_count))
print("\n== 材质面数 top20 ==")
for m, c in mat_hist.most_common(20):
    print("  %6d  %s" % (c, m))

# ---------- 玻璃 ----------
print("\n== 玻璃 ==")
for tag in ("coord2map/window_glass", "coord2map/window_glass_lit"):
    gg = [r for r in glass if r["mat"] == tag]
    if not gg:
        print("  %s: 0 面" % tag); continue
    sc_u = Counter(round(r["ax"]["u"][2], 4) for r in gg)
    sc_v = Counter(round(r["ax"]["v"][2], 4) for r in gg)
    ax_u = Counter(tuple(round(x, 3) for x in r["ax"]["u"][0]) for r in gg)
    area = sum(r["area"] for r in gg)
    xs = [r["c"][0] for r in gg]; ys = [r["c"][1] for r in gg]; zs = [r["c"][2] for r in gg]
    print("  %s: %d 面 面积合计 %.0f u2  中心 x[%.0f,%.0f] y[%.0f,%.0f] z[%.0f,%.0f]"
          % (tag, len(gg), area, min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
    print("     uaxis scale: %s" % dict(sc_u))
    print("     vaxis scale: %s" % dict(sc_v))
    print("     uaxis 方向: %s" % dict(ax_u.most_common(4)))
    print("     单面面积 中位 %.0f 最小 %.0f 最大 %.0f" % (
        sorted(r["area"] for r in gg)[len(gg)//2], min(r["area"] for r in gg), max(r["area"] for r in gg)))
    print("     lightmapscale: %s" % dict(Counter(r["lm"] for r in gg)))

# ---------- 屋面 ----------
print("\n== 屋面 coord2map/roof ==")
print("  面数 %d  面积合计 %.0f u2" % (len(roof), sum(r["area"] for r in roof)))
flat = [r for r in roof if r["n"][2] > 0.999]
slope = [r for r in roof if 0.02 < r["n"][2] <= 0.999]
down = [r for r in roof if r["n"][2] <= 0.02]
print("  朝上平面(n.z>0.999): %d   斜面: %d   向下/其它: %d" % (len(flat), len(slope), len(down)))

def ang_deg(a, b):
    c = max(-1.0, min(1.0, Q.dot(a, b)))
    return math.degrees(math.acos(c))

bins = Counter()
tiles = Counter()
samples = []
for r in slope:
    n = r["n"]
    up = (0.0, 0.0, 1.0)
    h = Q.sub(up, tuple(n[k] * Q.dot(up, n) for k in range(3)))
    if math.sqrt(Q.dot(h, h)) < 1e-6:
        continue
    upslope = Q.norm(h)
    dslope = (-upslope[0], -upslope[1], -upslope[2])
    for key, tgt in (("u", upslope), ("v", upslope)):
        d = r["ax"][key][0]
        dproj = Q.sub(d, tuple(n[k] * Q.dot(d, n) for k in range(3)))
        if math.sqrt(Q.dot(dproj, dproj)) < 1e-6:
            continue
        a = ang_deg(Q.norm(dproj), tgt)
        a = min(a, 180 - a)     # 方向正反都算"对齐"
        bins[(key, int(a // 15) * 15)] += 1
    tu = r["ax"]["u"][2] * 512
    tv = r["ax"]["v"][2] * 512
    tiles[(round(tu, 1), round(tv, 1))] += 1
    if len(samples) < 8:
        samples.append((r, a if False else None, upslope, dslope, tu, tv))

print("  【贴图轴 vs 坡向】夹角分箱（0=完全对齐坡向）：")
for (k, b), c in sorted(bins.items()):
    print("     %s 轴 %3d-%3d°: %d 面" % (k, b, b + 15, c))
print("  【一格贴图的世界尺寸】(u,v)：")
for (tu, tv), c in tiles.most_common(8):
    print("     %.1f x %.1f u  → %d 面（若贴图 4 行瓦，则一行 = %.1f u = %.2f m）"
          % (tu, tv, c, tv / 4.0, tv / 4.0 * 0.0254))

print("\n  样例斜面（前 8）：")
for r, _, us, ds, tu, tv in samples:
    print("     c=(%.0f,%.0f,%.0f) n=(%.3f,%.3f,%.3f) 面积 %.0f  u=%s scale=%.3f  v=%s scale=%.3f"
          % (r["c"][0], r["c"][1], r["c"][2], r["n"][0], r["n"][1], r["n"][2], r["area"],
             tuple(round(x, 2) for x in r["ax"]["u"][0]), r["ax"]["u"][2],
             tuple(round(x, 2) for x in r["ax"]["v"][0]), r["ax"]["v"][2]))
