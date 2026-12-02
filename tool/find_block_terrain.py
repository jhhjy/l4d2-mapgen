# 把地形位移顶点投影到 turn1 机位，找出画面左上那块“悬空岩石”对应的真实世界位置。
# 机位：setpos 4340 1200 492；setang 16 60 0，pitch 正=向下，所以视线俯 16°。
from srctools.vmf import VMF
import math

v = VMF.parse(r"maps\maze_ascent.vmf")
o = (4340, 1200, 492)
VFOV = 58.7
HFOV = 90.0


def project(p):
    dx, dy, dz = p[0] - o[0], p[1] - o[1], p[2] - o[2]
    h = math.hypot(dx, dy)
    if h < 10:
        return None
    yaw = math.degrees(math.atan2(dy, dx))
    pit = math.degrees(math.atan2(dz, h))
    sx = (0.5 + (yaw - 60) / HFOV) * 1536
    sy = (0.5 - (pit + 16) / VFOV) * 864
    return sx, sy, h


hits = []
for b in v.brushes:
    for s in b.sides:
        if not s.is_disp:
            continue
        start = s.disp_pos
        for r in range(9):
            for c in range(9):
                # 位移块顶面：起点 + 列 192 + 行 192，世界 z = 基高 + 位移距离
                p = (start.x + c * 192.0, start.y + r * 192.0, start.z + s._disp_verts[r * 9 + c].distance)
                sp = project(p)
                if sp and 430 <= sp[0] <= 620 and -40 <= sp[1] <= 230:
                    hits.append((round(sp[0]), round(sp[1]), round(p[0]), round(p[1]), round(p[2]), round(sp[2])))
for h in sorted(hits, key=lambda t: t[5]):
    print(h)
print("count", len(hits))
