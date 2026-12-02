# 找出 turn1 视角里“悬空棕块”对应的世界刷/刷实体。
# 做法：把每个 brush 的 8 个角投影到当前 1536x864 机位，筛出覆盖屏幕左上 420..620 区域的候选。
from srctools.vmf import VMF
import math

v = VMF.parse(r"maps\maze_ascent.vmf")
o = (4340, 1200, 430)


def scr(p):
    dx, dy, dz = p[0] - o[0], p[1] - o[1], p[2] - o[2]
    h = math.hypot(dx, dy)
    if h < 1:
        return None
    yaw = math.degrees(math.atan2(dy, dx))
    pit = math.degrees(math.atan2(dz, h))
    x = (yaw - 60) / 90 + 0.5
    y = 0.5 - (pit - 16) / 58.7
    return (x * 1536, y * 864, math.hypot(dx, dy, dz))


rows = []
for b in v.brushes:
    lo, hi = b.get_bbox()
    pts = []
    for x in (lo[0], hi[0]):
        for y in (lo[1], hi[1]):
            for z in (lo[2], hi[2]):
                s = scr((x, y, z))
                if s:
                    pts.append(s)
    if not pts:
        continue
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ds = [p[2] for p in pts]
    if max(xs) > 420 and min(xs) < 620 and max(ys) > 0 and min(ys) < 220:
        rows.append((
            round(min(ds)), b.id,
            tuple(round(q) for q in lo), tuple(round(q) for q in hi),
            round(min(xs)), round(max(xs)), round(min(ys)), round(max(ys)),
            b.sides[0].mat,
        ))

for r in sorted(rows)[:20]:
    print(r)
