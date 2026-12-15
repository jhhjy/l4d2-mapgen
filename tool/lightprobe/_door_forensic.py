# -*- coding: utf-8 -*-
"""门口取证：把参与门洞的每个 brush 原文摊开（材质/平面点/bbox），并量 mdl 模型尺寸。

不做任何修改，纯只读。输出用于判断：
 1) 门洞真实净宽到底是多少（沿哪根轴）
 2) 门口有没有真的被东西侵占
 3) 有没有重复 brush（共面 z-fighting）
"""
import sys
import struct
import math

sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q

VMF = sys.argv[1] if len(sys.argv) > 1 else \
    r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin30\golden_medium_wall_pin30.vmf"
raw = open(VMF, encoding='utf-8', errors='replace').read()

WANT = {579, 580, 581, 582, 571, 572, 573, 574, 3389, 3390, 3391, 3392, 3393, 3402}

solids = list(Q.blocks(raw, 'solid'))
print("solid 总数 %d" % len(solids))

def bbox_of(sides):
    allp = [q for s in sides for q in s['pts']]
    return (min(q[0] for q in allp), max(q[0] for q in allp),
            min(q[1] for q in allp), max(q[1] for q in allp),
            min(q[2] for q in allp), max(q[2] for q in allp))

cache = {}
for bi, (s0, ob, cb) in enumerate(solids):
    blk = raw[ob:cb + 1]
    sides = []
    for (ss0, sob, scb) in Q.sub_blocks(blk, 'side'):
        st = blk[sob:scb + 1]
        p = Q.plane_points(st)
        if p:
            sides.append({'pts': p, 'mat': Q.keyval(st, 'material') or 'UNKNOWN',
                          'text': st})
    if sides:
        cache[bi] = (sides, bbox_of(sides))

print("\n=== 门口相关 brush 原文 ===")
for bi in sorted(WANT):
    if bi not in cache:
        print("#%d 不存在" % bi)
        continue
    sides, bb = cache[bi]
    print("\n--- brush#%d  bbox x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]  %d 面 ---"
          % (bi, bb[0], bb[1], bb[2], bb[3], bb[4], bb[5], len(sides)))
    for si, s in enumerate(sides):
        p = s['pts']
        n = Q.norm(Q.cross(Q.sub(p[1], p[0]), Q.sub(p[2], p[0])))
        print("   face%d %-32s n=(%+.2f,%+.2f,%+.2f)  p0=(%.2f,%.2f,%.2f)"
              % (si, s['mat'], n[0], n[1], n[2], p[0][0], p[0][1], p[0][2]))

# 重复 brush 检测（同一 bbox + 同一材质集合）
print("\n=== 完全重合的 brush（bbox 相同且材质集合相同）===")
bykey = {}
for bi, (sides, bb) in cache.items():
    key = (tuple(round(v, 2) for v in bb), tuple(sorted(set(s['mat'] for s in sides))))
    bykey.setdefault(key, []).append(bi)
for k, v in bykey.items():
    if len(v) > 1:
        print("  bbox=%s mat=%s  →  brush %s" % (k[0], k[1], v))

# 门口侵占扫描：门洞 = x[-1070.8,-1014.8] × y[-2054.9,-2038.9] × z[295,423]
print("\n=== 侵占门洞体积的 brush（与 x[-1070.8,-1014.8] y[-2054.9,-2038.9] z[295,423] 有交）===")
BX = (-1070.8, -1014.8, -2054.9, -2038.9, 295.0, 423.0)
for bi, (sides, bb) in cache.items():
    ox = min(bb[1], BX[1]) - max(bb[0], BX[0])
    oy = min(bb[3], BX[3]) - max(bb[2], BX[2])
    oz = min(bb[5], BX[5]) - max(bb[4], BX[4])
    if ox > 0.01 and oy > 0.01 and oz > 0.01:
        print("  brush#%-5d bbox x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]  侵入 x%.1f y%.1f z%.1f  mat=%s"
              % (bi, bb[0], bb[1], bb[2], bb[3], bb[4], bb[5], ox, oy, oz,
                 sorted(set(s['mat'] for s in sides))))

# ---- mdl 尺寸 ----
print("\n=== checkpoint_door_-02.mdl 尺寸 ===")
mdl = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\models\props_doors\checkpoint_door_-02.mdl"
try:
    d = open(mdl, 'rb').read(160)
    ident, ver, chk = struct.unpack_from('<iii', d, 0)
    name = d[12:76].split(b'\x00')[0].decode('ascii', 'replace')
    eye = struct.unpack_from('<3f', d, 80)
    illum = struct.unpack_from('<3f', d, 92)
    hmin = struct.unpack_from('<3f', d, 104)
    hmax = struct.unpack_from('<3f', d, 116)
    print("  ident=%d version=%d name=%s" % (ident, ver, name))
    print("  hull_min=(%.2f, %.2f, %.2f)  hull_max=(%.2f, %.2f, %.2f)" % (hmin + hmax))
    print("  hull 尺寸  X=%.2f  Y=%.2f  Z=%.2f (单位=u)" % (hmax[0] - hmin[0], hmax[1] - hmin[1], hmax[2] - hmin[2]))
    print("  (Source MDL: 'hull' 是碰撞包围盒；X/Y 里较大的那个是门扇宽度方向)")
except Exception as e:
    print("  读不了：%r" % (e,))