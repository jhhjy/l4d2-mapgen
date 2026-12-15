# -*- coding: utf-8 -*-
"""找救援房间那扇 func_door_rotating（brush 门）的 brush 包围盒 → 作为它的 doorFaces。"""
import sys, re
sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q

VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin35\golden_medium_wall_pin35.vmf"
raw = open(VMF, "rb").read().decode("utf-8", "replace").lstrip("\ufeff")
TGT = (4609.715330197558, 4528.376691671036)

# 扫所有实体内含 solid 的，且 classname 含 func_door_rotating
for (e0, ob, cb) in Q.blocks(raw, "entity"):
    blk = raw[ob:cb + 1]
    m = re.search(r'"classname"\s*"([^"]*)"', blk)
    if not m or "func_door_rotating" not in m.group(1):
        continue
    pts = []
    for (t0, a, b) in Q.sub_blocks(blk, "solid"):
        for (u0, ua, ub) in Q.sub_blocks(blk[a:b + 1], "side"):
            pp = Q.plane_points(blk[ua:ub + 1])
            if pp:
                pts.extend(pp)
    if not pts:
        continue
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
    bb = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
    cx = (bb[0] + bb[1]) / 2; cy = (bb[2] + bb[3]) / 2
    if abs(cx - TGT[0]) < 260 and abs(cy - TGT[1]) < 260:
        print("%s  bbox x[%.2f, %.2f] y[%.2f, %.2f] z[%.1f, %.1f]  中心(%.2f, %.2f)" % (m.group(1), bb[0], bb[1], bb[2], bb[3], bb[4], bb[5], cx, cy))
