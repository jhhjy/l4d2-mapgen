# -*- coding: utf-8 -*-
"""门口取证 2：把每个目标 brush 的“父实体”查出来（world / func_detail / func_brush / ...），
并把门口那一带的 z 分层（谁是天/地/坎）算清楚。

判据：world 里的 solid 直接在 worldspawn 内；其余在某个 entity 块内。
"""
import re
import sys

sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q

VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin30\golden_medium_wall_pin30.vmf"
raw = open(VMF, encoding='utf-8', errors='replace').read()

WANT = {571, 572, 573, 574, 579, 580, 581, 582, 3389, 3390, 3391, 3392, 3393, 3402}

# 先按出现顺序给所有 solid 编号，记录 (start, end)
solids = list(Q.blocks(raw, 'solid'))
print("solid 总数（全文件）%d" % len(solids))

# 实体块范围
ents = list(Q.blocks(raw, 'entity'))
ent_ranges = []
for (s0, ob, cb) in ents:
    blk = raw[ob:cb + 1]
    cn = Q.keyval(blk, 'classname') or '(none)'
    ent_ranges.append((ob, cb, cn))
print("entity 块 %d" % len(ents))

# worldspawn 范围
world = None
for (ob, cb, cn) in ent_ranges:
    if cn == 'worldspawn':
        world = (ob, cb)
print("worldspawn 范围 %s" % (world,))

def owner(ob):
    # 找最内层包含 ob 的实体
    best = None
    for (a, b, cn) in ent_ranges:
        if a <= ob <= b:
            if best is None or (b - a) < (best[1] - best[0]):
                best = (a, b, cn)
    return best[2] if best else '?'

print("\n=== 目标 brush 的父实体 ===")
info = {}
for bi, (s0, ob, cb) in enumerate(solids):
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
    info[bi] = (bb, sorted(set(s['mat'] for s in sides)), owner(ob), (ob, cb))
    if bi in WANT:
        print("  #%-5d %-12s bbox x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]  %s"
              % (bi, info[bi][2], bb[0], bb[1], bb[2], bb[3], bb[4], bb[5], info[bi][1]))

# 门口一带 z 分层：统计所有与 x∈[-1100,-990] y∈[-2100,-1600] 有交的 brush，按 z 排序
print("\n=== 门口地带（x -1100..-990, y -2100..-1600）的 brush 按底面 z 排序 ===")
rows = []
for bi, (bb, mats, own, span) in info.items():
    if min(bb[1], -990) - max(bb[0], -1100) > 0 and min(bb[3], -1600) - max(bb[2], -2100) > 0:
        rows.append((bb[4], bb[5], bi, bb, mats, own))
rows.sort()
for z0, z1, bi, bb, mats, own in rows:
    print("  z[%7.2f,%7.2f] #%-5d %-12s x[%8.2f,%8.2f] y[%8.2f,%8.2f] %s"
          % (z0, z1, bi, own, bb[0], bb[1], bb[2], bb[3], mats))