# 只读解析：列出 p1 周围 600u 内的 prop_static/prop_physics，找贴住检查点的农舍模型。
import math
from srctools.vmf import VMF

vmf = VMF.parse(r"..\maps\campaign\wheat_c1.vmf")
p = (-1420.47, -3167.45)
rows = []
for ent in vmf.entities:
    model = ent['model']
    origin = ent['origin']
    if not model or not origin:
        continue
    o = str(origin).split()
    x, y, z = float(o[0]), float(o[1]), float(o[2])
    d = math.hypot(x - p[0], y - p[1])
    if d < 600:
        rows.append((d, model, x, y, z, ent['classname'], ent['targetname'] or ''))
for r in sorted(rows):
    print(f"d={r[0]:5.0f} {r[1]:55s} ({r[2]:.0f},{r[3]:.0f},{r[4]:.0f}) {r[5]} {r[6]}")
print("props", len(rows))
