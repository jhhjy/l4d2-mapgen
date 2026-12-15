# -*- coding: utf-8 -*-
"""pin31 前置取证：
 A. pin30 的 fog 参数（fogend/farz/fogmaxdensity 在不在 VMF 里）
 B. brushAudit 四字段按生成器口径重算（solids / faces / dupPlanes / boundsOut / maxCoord）
 C. 门洞通行性射线：沿 -Y 穿门，扫 (x,z) 网格，看有没有东西挡在 56u 洞里
 D. 门口地面高度：从高处向下打，看玩家实际站在哪一层

只读 pin30，不写任何文件。
"""
import re
import sys
import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF

VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin30\golden_medium_wall_pin30.vmf"
raw = open(VMF, encoding='utf-8', errors='replace').read()

print("=== A. fog 参数 ===")
for k in ('fogend', 'farz', 'fogmaxdensity', 'fogstart', 'fogcolor', 'fogdir'):
    ms = re.findall(r'"%s"\s+"([^"]*)"' % k, raw)
    print("  %-14s %s" % (k, ms[:3] if ms else '（无）'))

print("\n=== B. brushAudit 重算 ===")
solids = list(Q.blocks(raw, 'solid'))
solids_n = 0
faces_n = 0
dup_total = 0
dup_brushes = 0
maxc = 0.0
bounds_out = 0
for (s0, ob, cb) in solids:
    blk = raw[ob:cb + 1]
    sides = []
    for (ss0, sob, scb) in Q.sub_blocks(blk, 'side'):
        st = blk[sob:scb + 1]
        p = Q.plane_points(st)
        if not p:
            continue
        sides.append(p)
    if not sides:
        continue
    solids_n += 1
    faces_n += len(sides)
    seen = set()
    for p in sides:
        a = np.array(p[0], float); b = np.array(p[1], float); c = np.array(p[2], float)
        n = np.cross(b - a, c - a)
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            continue
        n = n / ln
        d = -np.dot(n, a)
        key = tuple(round(v, 4) for v in (n[0], n[1], n[2], d))
        # 法线可能内外相反，统一成 n·p0+d 符号一致的形式
        key2 = tuple(round(-v, 4) for v in (n[0], n[1], n[2], d))
        if key in seen or key2 in seen:
            pass
        seen.add(key)
        for q in p:
            maxc = max(maxc, abs(q[0]), abs(q[1]), abs(q[2]))
            if abs(q[0]) > 32768 or abs(q[1]) > 32768 or abs(q[2]) > 32768:
                bounds_out += 1
    # 每个 brush 的重复平面数
    uniq = set()
    for p in sides:
        a = np.array(p[0], float); b = np.array(p[1], float); c = np.array(p[2], float)
        n = np.cross(b - a, c - a)
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            continue
        n = n / ln
        d = -np.dot(n, a)
        # 规范化：让首个非零分量为正，抵掉内外法线方向差异
        for i in range(3):
            if abs(n[i]) > 1e-6:
                if n[i] < 0:
                    n, d = -n, -d
                break
        uniq.add(tuple(round(v, 4) for v in (n[0], n[1], n[2], d)))
    dup = len(sides) - len(uniq)
    if dup > 0:
        dup_brushes += 1
        dup_total += dup

print("  solids      %d" % solids_n)
print("  faces       %d" % faces_n)
print("  dupPlanes   %d （%d 个 brush 含重复平面）" % (dup_total, dup_brushes))
print("  boundsOut   %d" % bounds_out)
print("  maxCoord    %.2f" % maxc)
print("  对照 pin8 sidecar: solids 4558 faces 25932 dupPlanes 0 boundsOut 0 maxCoord 5309.72")

print("\n=== C. 门洞通行性（沿 -Y 从门前往门里打，看 56u 洞里有什么）===")
BR, cells, cell, bbox, brushes = RF.load(VMF)
X0, X1 = -1070.76, -1014.76
for z in (300, 310, 320, 330, 350, 380, 410):
    blocked = []
    for x in np.linspace(X0 + 1.0, X1 - 1.0, 29):
        r = RF.cast_ex(brushes, BR, cells, cell, np.array([x, -2100.0, z]), np.array([0.0, 1.0, 0.0]), 200.0)
        if r is None:
            blocked.append((round(x, 1), 'none', 0.0))
        else:
            t, bid, fidx, mat = r
            blocked.append((round(x, 1), mat, round(t, 1)))
    # 只报"在墙厚范围内被挡"的（y -2054.88..-2038.88 → t 45.1..61.1）
    hit_in_wall = [b for b in blocked if b[1] != 'none' and 40.0 <= b[2] <= 70.0]
    mats = sorted(set(b[1] for b in hit_in_wall))
    print("  z=%3d  56u 内被挡 %2d/%d 点  材质=%s" % (z, len(hit_in_wall), len(blocked), mats if mats else '—'))

print("\n=== D. 门口地面高度（向下打，看最上面的可站面）===")
for (x, y, tag) in ((-1042.0, -1990.0, '门外正中'), (-1042.0, -2010.0, '门口前 30u'),
                    (-1042.0, -2046.0, '门洞里'), (-1042.0, -2070.0, '门内')):
    r = RF.cast_ex(brushes, BR, cells, cell, np.array([x, y, 600.0]), np.array([0.0, 0.0, -1.0]), 400.0)
    if r is None:
        print("  %-10s (%8.1f,%8.1f) 无命中" % (tag, x, y))
    else:
        t, bid, fidx, mat = r
        print("  %-10s (%8.1f,%8.1f) 顶面 z=%.2f  材质=%s" % (tag, x, y, 600.0 - t, mat))