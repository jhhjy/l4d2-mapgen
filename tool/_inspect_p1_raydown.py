# 只读解析：从 p1 眼睛位置向下打一条射线，列出所有命中的水平/斜面及其材质与高度，
# 用来确认脚底那块白色水泥台到底是什么笔刷。
from srctools.bsp import BSP
from srctools import Vec

b = BSP(r"..\maps\campaign\wheat_c1.bsp")
b.read()
P = Vec(-1420.47, -3167.45, 581.0)
DOWN = Vec(0, 0, -1)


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
    vs = face_verts(f)
    if len(vs) < 3:
        return False
    n = f.plane.normal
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


hits = []
for f in b.faces:
    n = f.plane.normal
    denom = n.dot(DOWN)
    if abs(denom) < 1e-6:
        continue
    t = (f.plane.dist - n.dot(P)) / denom
    if t <= 0:
        continue
    q = P + DOWN * t
    if not point_in_face(f, q):
        continue
    vs = face_verts(f)
    bb_min = Vec(min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))
    bb_max = Vec(max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))
    hits.append((t, f.texinfo.mat, bb_min, bb_max, n.copy()))

for t, mat, bb_min, bb_max, n in sorted(hits, key=lambda h: h[0]):
    print(f"t={t:7.1f} z={P.z - t:7.1f} {mat:32s} bbox={bb_min}..{bb_max} n={n}")
