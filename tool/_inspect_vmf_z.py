# 只读解析：直接从 VMF 里对比地形笔刷与路面笔刷的 z 区间，确认谁盖住谁。
import math
from srctools.vmf import VMF

vmf = VMF.parse(r"..\maps\campaign\wheat_c1.vmf")
p = (-1420, -3167)
for solid in vmf.solids:
    mats = {s.material for s in solid.sides}
    if not mats:
        continue
    if not any(m in ("coord2map/farm_road", "nature/roaddirt03", "nature/hay001") for m in mats):
        continue
    pts = [p2 for s in solid.sides for p2 in s.planes for p2 in [p2] if False]
    # 用每个面的顶点集合求 bbox
    xs, ys, zs = [], [], []
    for s in solid.sides:
        for v in s.planes:
            xs.append(v.x); ys.append(v.y); zs.append(v.z)
    if not xs:
        continue
    cx, cy = sum(xs)/len(xs), sum(ys)/len(ys)
    if math.hypot(cx-p[0], cy-p[1]) > 500:
        continue
    print(f"{sorted(mats)[0]:28s} z={min(zs):6.1f}..{max(zs):6.1f} c=({cx:.0f},{cy:.0f}) sides={len(solid.sides)}")
