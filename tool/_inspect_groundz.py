# 只读解析：列出 p1 附近地面/地块面的高度与材质，确认路面是否被地形覆盖。
import math
from collections import Counter
from srctools.bsp import BSP
from srctools import Vec

b = BSP(r"..\maps\campaign\wheat_c1.bsp")
b.read()
p = Vec(-1420, -3167)
rows = []
for f in b.faces:
    mat = f.texinfo.mat
    pts = [v for e in f.edges for v in (e.a, e.b)]
    if not pts:
        continue
    cx = sum(v.x for v in pts) / len(pts)
    cy = sum(v.y for v in pts) / len(pts)
    near = any(math.hypot(v.x - p.x, v.y - p.y) < 220 for v in pts)
    if not near and math.hypot(cx - p.x, cy - p.y) > 400:
        continue
    zs = [v.z for v in pts]
    rows.append((mat, min(zs), max(zs), cx, cy))
for r in sorted(rows, key=lambda q: (q[0], q[1])):
    print(f"{r[0]:28s} z={r[1]:6.1f}..{r[2]:6.1f} c=({r[3]:.0f},{r[4]:.0f})")
print("材质计数", Counter(r[0] for r in rows).most_common(10))
