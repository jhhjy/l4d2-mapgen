# -*- coding: utf-8 -*-
"""第三扇门（func_door_rotating / rescue）的洞宽验证：找它两侧的 4u 立柱与过梁。"""
import sys
sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q
VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin30\golden_medium_wall_pin30.vmf"
raw = open(VMF, encoding='utf-8', errors='replace').read()
OX, OY = 4609.72, 4528.38

rows = []
for bi, (s0, ob, cb) in enumerate(Q.blocks(raw, 'solid')):
    blk = raw[ob:cb+1]
    pts = []
    mats = set()
    for (ss0, sob, scb) in Q.sub_blocks(blk, 'side'):
        st = blk[sob:scb+1]
        p = Q.plane_points(st)
        if p:
            pts += p
            mats.add(Q.keyval(st, 'material') or '?')
    if not pts:
        continue
    bb = (min(q[0] for q in pts), max(q[0] for q in pts),
          min(q[1] for q in pts), max(q[1] for q in pts),
          min(q[2] for q in pts), max(q[2] for q in pts))
    # 门附近 250u 内、且很薄（x 或 y 跨度 <= 8u）、竖直
    if abs((bb[0]+bb[1])/2 - OX) > 250 or abs((bb[2]+bb[3])/2 - OY) > 250:
        continue
    if bb[5] - bb[4] < 40:
        continue
    rows.append((bb, mats, bi))
rows.sort(key=lambda r: (r[0][0], r[0][2]))
print("救援门 (%.2f, %.2f) 附近竖直薄件：" % (OX, OY))
for bb, mats, bi in rows:
    print("  #%-5d x[%8.2f,%8.2f] y[%8.2f,%8.2f] z[%7.2f,%7.2f]  %s"
          % (bi, bb[0], bb[1], bb[2], bb[3], bb[4], bb[5], sorted(mats)))
# 猜测门洞在 x 方向
xs = sorted(set(round(bb[0],2) for bb,_,_ in rows) | set(round(bb[1],2) for bb,_,_ in rows))
print("\n候选平面 x：", xs)
