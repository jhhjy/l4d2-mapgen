# 只读解析：检查 p1 附近路面与地形的高度关系，确认路面是否被地形盖住。
import math
from srctools.bsp import BSP
from srctools import Vec

b = BSP(r"..\maps\campaign\wheat_c1.bsp")
b.read()
p = Vec(-1420, -3167)
for f in b.faces:
    mat = f.texinfo.mat
    if mat not in ("coord2map/farm_road", "coord2map/farm_rut"):
        continue
    pts = [v for e in f.edges for v in (e.a, e.b)]
    cx = sum(v.x for v in pts) / len(pts)
    cy = sum(v.y for v in pts) / len(pts)
    if math.hypot(cx - p.x, cy - p.y) > 400:
        continue
    zs = [v.z for v in pts]
    print(f"{mat:24s} z={min(zs):.1f}..{max(zs):.1f}  center=({cx:.0f},{cy:.0f})  pts={len(pts)}")
