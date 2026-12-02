# 只读解析：用平面方程 + 多边形包含判断，找出“p1 正下方/正上方”真实覆盖该点的 BSP 面。
# 之前按顶点距离过滤会漏掉超大笔刷（顶点都在 1000u 外），这里改成点是否落在面内。
import math
from srctools.bsp import BSP
from srctools import Vec

b = BSP(r"..\maps\campaign\wheat_c1.bsp")
b.read()
P = Vec(-1420.47, -3167.45, 581.0)


def face_verts(f):
    """取面的所有顶点（边端点去重）。"""
    out = []
    for e in f.edges:
        for v in (e.a, e.b):
            if all((v - o).len() > 1e-3 for o in out):
                out.append(v)
    return out


def point_in_face(f, p):
    """把点投影到面平面，做 2D 多边形包含判断。"""
    n = f.plane.normal
    if abs(n.dot(p) - f.plane.dist) > 1.0:
        return False
    vs = face_verts(f)
    if len(vs) < 3:
        return False
    # 选一个与法线不平行的投影轴，丢掉法线最大的分量
    ax = max(range(3), key=lambda i: abs(n[i]))
    keep = [i for i in range(3) if i != ax]
    poly = [(v[keep[0]], v[keep[1]]) for v in vs]
    x, y = p[keep[0]], p[keep[1]]
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi:
            inside = not inside
        j = i
    return inside


print(f"point {P}")
for f in b.faces:
    if not point_in_face(f, P):
        continue
    vs = face_verts(f)
    bb_min = Vec(min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))
    bb_max = Vec(max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))
    if bb_max.z < 400 or bb_min.z > 900:
        continue
    print(f"{f.texinfo.mat:32s} n={len(vs):2d} bbox={bb_min}..{bb_max} normal={f.plane.normal}")
