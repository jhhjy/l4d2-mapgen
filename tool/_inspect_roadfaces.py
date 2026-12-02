# 只读解析：列出 wheat_c1 BSP 里位于 p1 附近的土路面，核对实际 lightmap 尺寸与材质。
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
    if math.hypot(cx - p.x, cy - p.y) > 900:
        continue
    xs = [v.x for v in pts]
    ys = [v.y for v in pts]
    print(f"{mat:24s} area={f.area:9.1f} lm_size={f.lightmap_size} lm_mins={f.lightmap_mins} bbox=({min(xs):.0f},{min(ys):.0f})..({max(xs):.0f},{max(ys):.0f})")
