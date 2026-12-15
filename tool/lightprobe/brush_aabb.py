# -*- coding: utf-8 -*-
"""算 brush 的真实包围盒（plane 三点是无限平面上的任意点，直接用会得到偏大的假 bbox）。

【为什么写】brushes_near.py 用 "plane 三点" 的 min/max 当 bbox，实测在 pin34 上把一笔墙
报成 x_max=-1074.40，而它的真实面在 -1070.76 —— 偏 3.6u，用它量门净宽会得出 6.75u 的假值。
本模块用标准的"半空间求交"求真实顶点：
  1. 每个 side 的 plane 三点 → 法线 n 与偏移 d（n·x = d），VMF 约定法线朝外，刷子 = 所有背面半空间交集；
  2. 任取三个平面解线性方程组得候选顶点，保留满足全部 n·x <= d + EPS 的点；
  3. 顶点集合的 min/max 就是真实 AABB（凸多面体，精确）。

用法（独立跑）:
  python brush_aabb.py <vmf> <x> <y> <z> [半径u]
"""
import re
import sys

import numpy as np

EPS = 1e-3


def plane_normal(p1, p2, p3):
    """VMF 三点平面 → (单位法线, 偏移)。法线朝刷子外侧。"""
    v1 = np.array(p2, dtype=float) - np.array(p1, dtype=float)
    v2 = np.array(p3, dtype=float) - np.array(p1, dtype=float)
    n = np.cross(v1, v2)
    ln = np.linalg.norm(n)
    if ln < 1e-9:
        return None, None
    n = n / ln
    d = float(np.dot(n, np.array(p1, dtype=float)))
    return n, d


def true_bbox(planes):
    """planes: [(n,d), ...] → (min3, max3) 或 None。

    VMF 里 plane 三点的绕序方向不保证一致（生成器写盘顺序各异），
    所以对两种朝向都试一次（法线朝外 n·x<=d / 朝内 n·x>=d），
    取能求出顶点集合的那种。
    """
    m = len(planes)
    if m < 4:
        return None
    N = np.array([p[0] for p in planes])          # (m,3)
    D = np.array([p[1] for p in planes])          # (m,)
    triples = [(i, j, k) for i in range(m - 2) for j in range(i + 1, m - 1) for k in range(j + 1, m)]
    for sign in (1.0, -1.0):
        best = None
        for i, j, k in triples:
            A = N[[i, j, k]]
            if abs(np.linalg.det(A)) < 1e-6:
                continue
            x = np.linalg.solve(A, D[[i, j, k]])
            if np.all(sign * (N @ x) <= sign * D + EPS):
                if best is None:
                    best = [x.copy(), x.copy()]
                else:
                    best[0] = np.minimum(best[0], x)
                    best[1] = np.maximum(best[1], x)
        if best is not None:
            return best
    return None


def parse_brushes(text):
    """返回 [{'bbox':(6,), 'mat':'', 'owner':'', 'sides':n}]。"""
    lines = text.split('\n')
    n = len(lines)

    # 实体行区间 → classname
    ent_ranges = []
    i = 0
    while i < n:
        if lines[i].strip() == 'entity':
            j = i
            depth = 0
            started = False
            while j < n:
                depth += lines[j].count('{')
                if lines[j].count('{'):
                    started = True
                depth -= lines[j].count('}')
                if started and depth <= 0:
                    break
                j += 1
            cls = ''
            for k in range(i, min(j + 1, n)):
                m = re.search(r'"classname"\s+"([^"]+)"', lines[k])
                if m:
                    cls = m.group(1)
                    break
            ent_ranges.append((i, j, cls))
            i = j + 1
        else:
            i += 1

    out = []
    i = 0
    while i < n:
        if lines[i].strip() == 'solid':
            j = i
            depth = 0
            started = False
            while j < n:
                depth += lines[j].count('{')
                if lines[j].count('{'):
                    started = True
                depth -= lines[j].count('}')
                if started and depth <= 0:
                    break
                j += 1
            block = '\n'.join(lines[i:j + 1])
            planes = []
            mats = []
            for sm in re.finditer(r'side\s*\n\s*\{(.*?)\n\s*\}', block, re.S):
                s = sm.group(1)
                pm = re.search(
                    r'"plane"\s+"\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)\s*'
                    r'\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)\s*'
                    r'\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)"', s)
                if not pm:
                    continue
                v = [float(pm.group(t)) for t in range(1, 10)]
                nn, dd = plane_normal(v[0:3], v[3:6], v[6:9])
                if nn is None:
                    continue
                planes.append((nn, dd))
                mm = re.search(r'"material"\s+"([^"]+)"', s)
                if mm:
                    mats.append(mm.group(1).strip().strip('"').lower())
            if len(planes) >= 4:
                bb = true_bbox(planes)
                if bb is not None:
                    owner = ''
                    for a, b, cls in ent_ranges:
                        if a <= i <= b:
                            owner = cls
                            break
                    mat = max(set(mats), key=mats.count) if mats else '?'
                    out.append({'bbox': (bb[0][0], bb[0][1], bb[0][2],
                                         bb[1][0], bb[1][1], bb[1][2]),
                                'mat': mat, 'owner': owner, 'sides': len(planes)})
            i = j + 1
        else:
            i += 1
    return out


def main():
    vmf = sys.argv[1]
    cx, cy, cz = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    rad = float(sys.argv[5]) if len(sys.argv) > 5 else 160.0
    text = open(vmf, 'rb').read().decode('latin-1')
    br = parse_brushes(text)
    print('brush %d 笔' % len(br))
    hits = []
    for b in br:
        bb = b['bbox']
        dx = max(bb[0] - cx, 0, cx - bb[3])
        dy = max(bb[1] - cy, 0, cy - bb[4])
        dz = max(bb[2] - cz, 0, cz - bb[5])
        if dx * dx + dy * dy + dz * dz <= rad * rad:
            hits.append(b)
    print('命中 %d 笔（半径 %.0f u）' % (len(hits), rad))
    for b in sorted(hits, key=lambda t: (t['bbox'][2], t['bbox'][0])):
        bb = b['bbox']
        print('  x[%9.2f,%9.2f] y[%9.2f,%9.2f] z[%8.1f,%8.1f] %-30s %-10s 面%d' % (
            bb[0], bb[3], bb[1], bb[4], bb[2], bb[5], b['mat'], b['owner'] or '-', b['sides']))
    return 0


if __name__ == '__main__':
    sys.exit(main())