# =============================================================================
# r508_vmf_degenerate.py —— 全量扫退化刷体（体积≈0 或面积极小），定位 unbounded volume 元凶
#
# 为什么需要：metro c2 的 vbsp 死在 partition 阶段并报
#   "BSP node with unbounded volume (material: TOOLS/TOOLSNODRAW, near 507.8 -1560.8 -768)"
# 凸刷体本身平面都合法（已用 r508_vmf_brushprobe 验证），那更可能是某个刷体的
# 体积/面积退化成 0 —— vbsp 拿它做切分面时得不到有限半空间。
#
# 用法：py -3 tool\r508_vmf_degenerate.py <x.vmf> [--near x,y,z] [--top 20]
# =============================================================================
import itertools
import re
import sys

EPS = 1e-3


def parse_solids(txt):
    """返回 [(solid_id, [(material, p0, p1, p2)])]"""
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
        sid = re.search(r'"id"\s+"(\d+)"', body)
        sides = []
        for sm in re.finditer(r'^\t*side\s*$', body, re.M):
            b0 = body.find('{', sm.end())
            if b0 < 0:
                continue
            d, p = 1, b0 + 1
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
            pts = [tuple(float(x) for x in g.split()) for g in pl.groups()]
            sides.append((mat.group(1) if mat else '?', pts[0], pts[1], pts[2]))
        out.append((sid.group(1) if sid else '?', sides))
    return out


def plane(p0, p1, p2):
    u = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    v = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    ln = (n[0] ** 2 + n[1] ** 2 + n[2] ** 2) ** 0.5
    if ln < 1e-9:
        return None, 0.0
    n = (n[0] / ln, n[1] / ln, n[2] / ln)
    return (n, n[0] * p0[0] + n[1] * p0[1] + n[2] * p0[2]), ln / 2.0  # 第二项=三点三角形面积


def solve3(pls):
    (n1, d1), (n2, d2), (n3, dd3) = pls
    det = (n1[0] * (n2[1] * n3[2] - n2[2] * n3[1])
           - n1[1] * (n2[0] * n3[2] - n2[2] * n3[0])
           + n1[2] * (n2[0] * n3[1] - n2[1] * n3[0]))
    if abs(det) < 1e-6:
        return None

    def d3(a, b, c):
        return (a[0] * (b[1] * c[2] - b[2] * c[1])
                - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0]))
    return (d3((d1, n1[1], n1[2]), (d2, n2[1], n2[2]), (dd3, n3[1], n3[2])) / det,
            d3((n1[0], d1, n1[2]), (n2[0], d2, n2[2]), (n3[0], dd3, n3[2])) / det,
            d3((n1[0], n1[1], d1), (n2[0], n2[1], d2), (n3[0], n3[1], dd3)) / det)


def main():
    path = sys.argv[1]
    near = None
    if '--near' in sys.argv:
        near = tuple(float(v) for v in sys.argv[sys.argv.index('--near') + 1].split(','))
    top = int(sys.argv[sys.argv.index('--top') + 1]) if '--top' in sys.argv else 20

    txt = open(path, encoding='utf8', errors='replace').read()
    solids = parse_solids(txt)
    rows = []
    for sid, sides in solids:
        pls, areas = [], []
        for mat, a, b, c in sides:
            pl, ar = plane(a, b, c)
            if pl:
                pls.append(pl)
                areas.append(ar)
        if len(pls) < 4:
            rows.append((0.0, sid, '平面不足', 0.0, 0.0))
            continue
        verts = set()
        for tri in itertools.combinations(range(len(pls)), 3):
            p = solve3([pls[tri[0]], pls[tri[1]], pls[tri[2]]])
            if p is None:
                continue
            if all(n[0] * p[0] + n[1] * p[1] + n[2] * p[2] >= d - EPS for (n, d) in pls):
                verts.add(tuple(round(c, 3) for c in p))
        # 体积：用凸包顶点相对首点的四面体累加（顶点数少时可接受）
        vol = 0.0
        if len(verts) >= 4:
            vs = sorted(verts)
            o = vs[0]
            for i in range(1, len(vs) - 2):
                a, b, c = vs[i], vs[i + 1], vs[i + 2]
                u = (a[0] - o[0], a[1] - o[1], a[2] - o[2])
                v = (b[0] - o[0], b[1] - o[1], b[2] - o[2])
                w = (c[0] - o[0], c[1] - o[1], c[2] - o[2])
                vol += abs(u[0] * (v[1] * w[2] - v[2] * w[1])
                           - u[1] * (v[0] * w[2] - v[2] * w[0])
                           + u[2] * (v[0] * w[1] - v[1] * w[0])) / 6.0
        # 顶点少时按凸包顺序累加会有误差，这里只用来抓「≈0」，不追求精确
        rows.append((vol, sid, '', min(areas) if areas else 0.0, max(areas) if areas else 0.0))

    print(f'solid {len(solids)} 个；体积最小的 {top} 个：')
    for vol, sid, note, amin, amax in sorted(rows)[:top]:
        print(f'  vol={vol:12.3f}  id={sid:>6s}  最小面 {amin:9.4f}  最大面 {amax:12.2f} {note}')

    tiny = [r for r in rows if r[0] < 1.0]
    print(f'体积 <1 立方单位的刷体：{len(tiny)}')
    for vol, sid, note, amin, amax in tiny[:top]:
        print(f'  vol={vol:10.4f} id={sid} 最小面 {amin:.4f}')

    if near:
        print(f'距离 {near} 30 单位内的刷体中心未单列（按体积排序已覆盖）')


if __name__ == '__main__':
    main()

