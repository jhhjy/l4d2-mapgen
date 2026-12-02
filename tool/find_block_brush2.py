# 修正俯仰角后，把每个 world brush 的包围盒投影到 turn1 机位，
# 找出画面左上棕色方块覆盖范围内的刷体。
from srctools.vmf import VMF
import math

v = VMF.parse(r"maps\maze_ascent.vmf")
o = (4340, 1200, 492)
VFOV = 58.7
HFOV = 90.0


def project(p):
    dx, dy, dz = p[0] - o[0], p[1] - o[1], p[2] - o[2]
    h = math.hypot(dx, dy)
    if h < 1:
        return None
    yaw = math.degrees(math.atan2(dy, dx))
    pit = math.degrees(math.atan2(dz, h))
    sx = (0.5 + (yaw - 60) / HFOV) * 1536
    sy = (0.5 - (pit + 16) / VFOV) * 864
    return sx, sy, h


rows = []
for b in v.brushes:
    lo, hi = b.get_bbox()
    pts = []
    for x in (lo[0], hi[0]):
        for y in (lo[1], hi[1]):
            for z in (lo[2], hi[2]):
                sp = project((x, y, z))
                if sp:
                    pts.append(sp)
    if not pts:
        continue
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ds = [p[2] for p in pts]
    if max(xs) > 430 and min(xs) < 620 and max(ys) > -40 and min(ys) < 230:
        rows.append((
            round(min(ds)), b.id,
            tuple(round(q) for q in lo), tuple(round(q) for q in hi),
            round(min(xs)), round(max(xs)), round(min(ys)), round(max(ys)),
            b.sides[0].mat,
        ))

for r in sorted(rows)[:30]:
    print(r)
