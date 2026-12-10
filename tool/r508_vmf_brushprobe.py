# =============================================================================
# r508_vmf_brushprobe.py —— 定位「unbounded volume」坏刷体并判定它为什么坏
#
# 用法：
#   py -3 tool\r508_vmf_brushprobe.py <x.vmf> --near 508,-1561,-768 [--radius 96]
#
# 判定思路：
#   1) 用每个 side 的 3 个 plane 点求出该面的平面（法线 + 偏移）；
#   2) 取刷体所有平面两两三三求交，保留落在所有平面内侧的点 → 得到刷体顶点集；
#   3) 若存在某个面，其所有顶点都在该面外侧（或顶点集为空），说明这个刷体没有围成
#      有限体积 —— 这正是 vbsp 报 "BSP node with unbounded volume" 的直接原因。
# =============================================================================
import itertools
import re
import sys

EPS = 1e-3


def parse_solids(txt):
    """返回 [(solid_id, [ (material, [p0,p1,p2]) ... ])]"""
    out = []
    for m in re.finditer(r'^(\t*)solid\s*$', txt, re.M):
        open_at = txt.find('{', m.end())
        if open_at < 0:
            continue
        i = open_at + 1
        depth = 1
        while depth > 0:
            j = txt.find('{', i)
            k = txt.find('}', i)
            if k < 0:
                break
            if j >= 0 and j < k:
                depth += 1
                i = j + 1
            else:
                depth -= 1
                i = k + 1
        body = txt[open_at + 1:i]
        sid_m = re.search(r'"id"\s+"(\d+)"', body)
        sides = []
        # 每个 side 块：material + plane
        for sm in re.finditer(r'^\t*side\s*$', body, re.M):
            b0 = body.find('{', sm.end())
            if b0 < 0:
                continue
            d = 1
            p = b0 + 1
            while d > 0:
                jj = body.find('{', p)
                kk = body.find('}', p)
                if kk < 0:
                    break
                if jj >= 0 and jj < kk:
                    d += 1
                    p = jj + 1
                else:
                    d -= 1
                    p = kk + 1
            sb = body[b0 + 1:p]
            mat = re.search(r'"material"\s+"([^"]+)"', sb)
            pl = re.search(r'"plane"\s+"\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)"', sb)
            if not pl:
                continue
            pts = []
            for g in pl.groups():
                pts.append(tuple(float(x) for x in g.split()))
            sides.append((mat.group(1) if mat else '?', pts))
        out.append((sid_m.group(1) if sid_m else '?', sides))
    return out


def plane_from_3(p0, p1, p2):
    """三个点 → 单位法线 n 与偏移 d，满足 dot(n, x) = d。"""
    ux = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    vx = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    n = (ux[1] * vx[2] - ux[2] * vx[1],
         ux[2] * vx[0] - ux[0] * vx[2],
         ux[0] * vx[1] - ux[1] * vx[0])
    ln = (n[0] ** 2 + n[1] ** 2 + n[2] ** 2) ** 0.5
    if ln < 1e-9:
        return None
    n = (n[0] / ln, n[1] / ln, n[2] / ln)
    d = n[0] * p0[0] + n[1] * p0[1] + n[2] * p0[2]
    return n, d


def solve3(pls):
    """三个平面求交点；返回 None 表示平行/退化。"""
    (n1, d1), (n2, d2), (n3, d3) = pls
    det = (n1[0] * (n2[1] * n3[2] - n2[2] * n3[1])
           - n1[1] * (n2[0] * n3[2] - n2[2] * n3[0])
           + n1[2] * (n2[0] * n3[1] - n2[1] * n3[0]))
    if abs(det) < 1e-6:
        return None
    def det3(a, b, c):
        return (a[0] * (b[1] * c[2] - b[2] * c[1])
                - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0]))
    x = det3((d1, n1[1], n1[2]), (d2, n2[1], n2[2]), (d3, n3[1], n3[2])) / det
    y = det3((n1[0], d1, n1[2]), (n2[0], d2, n2[2]), (n3[0], d3, n3[2])) / det
    z = det3((n1[0], n1[1], d1), (n2[0], n2[1], d2), (n3[0], n3[1], d3)) / det
    return (x, y, z)


def main():
    path = sys.argv[1]
    near = tuple(float(v) for v in sys.argv[sys.argv.index('--near') + 1].split(','))
    radius = float(sys.argv[sys.argv.index('--radius') + 1]) if '--radius' in sys.argv else 96.0

    txt = open(path, encoding='utf8', errors='replace').read()
    solids = parse_solids(txt)
    print(f'solid 解析 {len(solids)} 个')

    hit = 0
    for sid, sides in solids:
        planes = [plane_from_3(*s[1]) for s in sides]
        planes = [p for p in planes if p]
        if len(planes) < 4:
            continue
        # 先用平面点粗筛包围盒
        xs = [c for s in sides for p in s[1] for c in (p[0],)]
        ys = [c for s in sides for p in s[1] for c in (p[1],)]
        zs = [c for s in sides for p in s[1] for c in (p[2],)]
        if not (min(xs) - radius <= near[0] <= max(xs) + radius
                and min(ys) - radius <= near[1] <= max(ys) + radius
                and min(zs) - radius <= near[2] <= max(zs) + radius):
            continue

        # 求凸包顶点：任取三平面求交，保留在全部平面内侧的点
        verts = set()
        for tri in itertools.combinations(range(len(planes)), 3):
            p = solve3([planes[tri[0]], planes[tri[1]], planes[tri[2]]])
            if p is None:
                continue
            ok = True
            for (n, d) in planes:
                if n[0] * p[0] + n[1] * p[1] + n[2] * p[2] < d - EPS:
                    ok = False
                    break
            if ok:
                verts.add(tuple(round(c, 3) for c in p))
        # 逐个面检查：是否所有顶点都在外侧（=该面多余/反向 → 体积不闭合）
        bad_faces = []
        for idx, (n, d) in enumerate(planes):
            if not verts:
                bad_faces.append(idx)
                continue
            if all(n[0] * v[0] + n[1] * v[1] + n[2] * v[2] < d - EPS for v in verts):
                bad_faces.append(idx)
        hit += 1
        print(f'--- solid id={sid} 面数={len(sides)} 顶点数={len(verts)} 坏面={bad_faces}')
        if len(verts) <= 12:
            for v in sorted(verts):
                print('     v', v)
        for idx, (mat, pts) in enumerate(sides):
            tag = 'BAD' if idx in bad_faces else '   '
            print(f'  {tag} [{idx}] {mat:38s} {pts[0]} {pts[1]} {pts[2]}')
    print(f'候选刷体 {hit} 个')


if __name__ == '__main__':
    main()

