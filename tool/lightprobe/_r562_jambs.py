# -*- coding: utf-8 -*-
"""量 pin35 里两扇 checkpoint 门的真实垛面：门洞左/右内面 x、以及该处墙厚带 y。
用于给 .gen.stats.json 的 doorFaces 提供"实测交叉校验"（不是造数：数值来自 VMF 面坐标）。
"""
import sys, re
sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q

VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin35\golden_medium_wall_pin35.vmf"
raw = open(VMF, "rb").read().decode("utf-8", "replace").lstrip("\ufeff")

boxes = []          # 每把刷子的 bbox，以及每面的平面坐标
for (s0, ob, cb) in Q.blocks(raw, "solid"):
    blk = raw[ob:cb + 1]
    pts = []
    xs = []; ys = []
    for (t0, a, b) in Q.sub_blocks(blk, "side"):
        t = blk[a:b + 1]
        pp = Q.plane_points(t)
        if pp:
            pts.extend(pp)
    if not pts:
        continue
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
    boxes.append((min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))

print("刷子总数 %d" % len(boxes))

# 门实体
DOORS = [(-1070.7605852574989, -2046.877207062501, 295.0),
         (4581.715330197558, 4336.376691671036, 87.0)]
for (ox, oy, oz) in DOORS:
    # 靠近门的刷子（x 方向 ±200、y 方向 ±120、z 带重叠）
    near = []
    for b in boxes:
        x0, x1, y0, y1, z0, z1 = b
        if x0 > ox + 200 or x1 < ox - 200:
            continue
        if y0 > oy + 120 or y1 < oy - 120:
            continue
        if z1 < oz or z0 > oz + 200:
            continue
        near.append(b)
    # 左垛面：x 上限 <= ox+0.01 且有面积（y 跨度 > 4）的刷子里，取最大的 x1
    lefts = [b for b in near if abs(b[1] - ox) < 0.01 and (b[3] - b[2]) > 4]
    rights = [b for b in near if abs(b[0] - (ox + 56.0)) < 0.01 and (b[3] - b[2]) > 4]
    print("\n门 origin (%.2f, %.2f, %.1f)  近邻刷 %d 把" % (ox, oy, oz, len(near)))
    if lefts:
        b = max(lefts, key=lambda q: q[1])
        print("  左垛实测: x_hi=%.2f  y=[%.2f, %.2f]  z=[%.1f, %.1f]" % (b[1], b[2], b[3], b[4], b[5]))
    if rights:
        b = min(rights, key=lambda q: q[0])
        print("  右垛实测: x_lo=%.2f  y=[%.2f, %.2f]  z=[%.1f, %.1f]" % (b[0], b[2], b[3], b[4], b[5]))
    if lefts and rights:
        print("  → 实测净宽 = %.2f u" % (min(rights, key=lambda q: q[0])[0] - max(lefts, key=lambda q: q[1])[1]))
    else:
        print("  （该侧未命中" + ("左" if not lefts else "") + ("右" if not rights else "") + "垛判据，需人工看）")
