# 只读解析：列出 p1 周围 320u 内的所有 BSP 面，按材质聚合 bbox，定位贴住检查点的农舍/门廊。
import math
from collections import defaultdict
from srctools.bsp import BSP
from srctools import Vec

b = BSP(r"..\maps\campaign\wheat_c1.bsp")
b.read()
p = Vec(-1420.47, -3167.45)
agg = defaultdict(lambda: [1e9, 1e9, 1e9, -1e9, -1e9, -1e9, 0])
for f in b.faces:
    pts = [v for e in f.edges for v in (e.a, e.b)]
    if not pts:
        continue
    if not any(math.hypot(v.x - p.x, v.y - p.y) < 1000 for v in pts):
        continue
    a = agg[f.texinfo.mat]
    for v in pts:
        a[0] = min(a[0], v.x); a[1] = min(a[1], v.y); a[2] = min(a[2], v.z)
        a[3] = max(a[3], v.x); a[4] = max(a[4], v.y); a[5] = max(a[5], v.z)
    a[6] += 1
for mat, a in sorted(agg.items(), key=lambda kv: -kv[1][6]):
    print(f"{mat:32s} n={a[6]:3d} bbox=({a[0]:.0f},{a[1]:.0f},{a[2]:.0f})..({a[3]:.0f},{a[4]:.0f},{a[5]:.0f})")

