# -*- coding: utf-8 -*-
"""门洞净宽溯源：完全复刻 qprobe.py 的口径（right 轴投影 + 250u/160u 过滤），
把参与 40u 的那个门的所有候选面按 offset 排序打出来，并标注所属 solid 索引与 bbox。

用途：确认到底哪两个面在卡 40u，动刀前先把"到底动哪一笔"钉死，不靠猜。
"""
import sys
import json
import math

sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q

VMF = sys.argv[1] if len(sys.argv) > 1 else \
    r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin30\golden_medium_wall_pin30.vmf"

raw = open(VMF, encoding='utf-8', errors='replace').read()

# 门实体
doors = []
for (s0, ob, cb) in Q.blocks(raw, 'entity'):
    blk = raw[ob:cb + 1]
    if Q.keyval(blk, 'classname') == 'prop_door_rotating' or 'checkpoint_door' in (Q.keyval(blk, 'model') or ''):
        doors.append({'model': Q.keyval(blk, 'model'), 'angles': Q.keyval(blk, 'angles'),
                      'origin': [float(v) for v in (Q.keyval(blk, 'origin') or '0 0 0').split()]})

# 面（带 solid 索引 + 该 solid 的 bbox）
faces = []
brush_bbox = {}
for bi, (s0, ob, cb) in enumerate(Q.blocks(raw, 'solid')):
    blk = raw[ob:cb + 1]
    sides = []
    for (ss0, sob, scb) in Q.sub_blocks(blk, 'side'):
        st = blk[sob:scb + 1]
        p = Q.plane_points(st)
        if p:
            sides.append({'pts': p, 'mat': Q.keyval(st, 'material') or 'UNKNOWN'})
    if not sides:
        continue
    allp = [q for s in sides for q in s['pts']]
    bb = (min(q[0] for q in allp), max(q[0] for q in allp),
          min(q[1] for q in allp), max(q[1] for q in allp),
          min(q[2] for q in allp), max(q[2] for q in allp))
    brush_bbox[bi] = bb
    planes = Q.solid_planes(sides)
    for si, s in enumerate(sides):
        p = s['pts']
        n = Q.norm(Q.cross(Q.sub(p[1], p[0]), Q.sub(p[2], p[0])))
        poly = Q.face_polygon(planes, si)
        area = Q.newell_area(poly)
        if len(poly) < 3 or area <= 1e-6:
            poly = list(p)
        k = len(poly)
        center = (sum(q[0] for q in poly) / k, sum(q[1] for q in poly) / k, sum(q[2] for q in poly) / k)
        faces.append({'brush': bi, 'mat': s['mat'], 'n': n, 'center': center, 'area': area})

for d in doors:
    print("=" * 100)
    print("door %s origin=%s angles=%s" % (d['model'], d['origin'], d['angles']))
    yaw = d['angles'].split()
    yaw_deg = float(yaw[1]) if len(yaw) >= 2 else 0.0
    rad = math.radians(yaw_deg - 90.0)
    right = (math.cos(rad), math.sin(rad), 0.0)
    print("   right 轴 = (%.3f, %.3f, %.3f)  →  净宽沿此轴量" % right)
    o = d['origin']
    cands = []
    for f in faces:
        n = f['n']
        if abs(n[2]) > 0.2:
            continue
        if abs(n[0] * right[0] + n[1] * right[1]) <= 0.9:
            continue
        dx = f['center'][0] - o[0]
        dy = f['center'][1] - o[1]
        dz = f['center'][2] - o[2]
        if dx * dx + dy * dy > 250.0 ** 2 or abs(dz) > 160:
            continue
        off = n[0] * dx + n[1] * dy
        cands.append((round(off, 2), f))
    cands.sort(key=lambda x: x[0])
    print("   候选 %d 面（offset 由负到正）：" % len(cands))
    for off, f in cands:
        bb = brush_bbox[f['brush']]
        print("     off=%8.2f  %-30s  brush#%-5d bbox x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]  n=(%.2f,%.2f)"
              % (off, f['mat'], f['brush'], bb[0], bb[1], bb[2], bb[3], bb[4], bb[5], f['n'][0], f['n'][1]))
    neg = [c for c in cands if c[0] <= -8]
    pos = [c for c in cands if c[0] >= 8]
    if neg and pos:
        print("   >>> 净宽 = |%.2f| + |%.2f| = %.2f" % (pos[0][0], neg[-1][0],
                                                       abs(pos[0][0]) + abs(neg[-1][0])))
        print("   >>> 卡口两侧：neg 面 brush#%d（%s）   pos 面 brush#%d（%s）"
              % (neg[-1][1]['brush'], neg[-1][1]['mat'], pos[0][1]['brush'], pos[0][1]['mat']))
    else:
        print("   >>> UNKNOWN")