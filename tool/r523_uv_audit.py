# -*- coding: utf-8 -*-
"""
r523_uv_audit.py —— 全图纹理轴体检（只读）
用途：r521 查出的“纹理轴与面法线平行 → 光图基向量退化 → 墙面纯红”是生成器级缺陷，
      这里对全部战役 VMF 做一次普查，确认有多少张图被同一个 bug 污染。
输出：每张图的 面数 / 退化面数 / 占比，以及总计。
"""
import math
import re
import sys
import os

PLANE_RE = re.compile(
    r'"plane"\s+"\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)'
    r'\s+\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)'
    r'\s+\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)"'
)
SIDE_RE = re.compile(r'(?s)side\r?\n\t\t\{\r?\n(.*?)\r?\n\t\t\}')
AXIS_RE = re.compile(r'"(u|v)axis"\s+"\[([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+[-\d.]+\]\s*[-\d.eE]+"')


def normal(p0, p1, p2):
    a = (p0[0] - p1[0], p0[1] - p1[1], p0[2] - p1[2])
    b = (p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2])
    n = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    l = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
    if l < 1e-9:
        return None
    return (n[0] / l, n[1] / l, n[2] / l)


def audit(path):
    text = open(path, 'r', encoding='utf-8', errors='replace').read()
    total = 0
    bad = 0
    for m in SIDE_RE.finditer(text):
        body = m.group(1)
        pm = PLANE_RE.search(body)
        if not pm:
            continue
        pts = [tuple(float(pm.group(i)) for i in (1, 2, 3)),
               tuple(float(pm.group(i)) for i in (4, 5, 6)),
               tuple(float(pm.group(i)) for i in (7, 8, 9))]
        n = normal(*pts)
        if not n:
            continue
        total += 1
        axes = {a.group(1): (float(a.group(2)), float(a.group(3)), float(a.group(4))) for a in AXIS_RE.finditer(body)}
        for k, v in axes.items():
            dot = abs(v[0] * n[0] + v[1] * n[1] + v[2] * n[2])
            if dot > 0.996:
                bad += 1
                break
    return total, bad


def main(root):
    rows = []
    for dirpath, _, files in os.walk(root):
        for f in files:
            if not f.lower().endswith('.vmf'):
                continue
            p = os.path.join(dirpath, f)
            try:
                t, b = audit(p)
            except Exception as e:
                rows.append((f, -1, -1, str(e)))
                continue
            rows.append((f, t, b, ''))
    print('%-46s %8s %8s %7s' % ('VMF', '面数', '退化面', '占比'))
    tot = totbad = 0
    for name, t, b, err in sorted(rows):
        if t < 0:
            print('%-46s 读取失败 %s' % (name, err))
            continue
        pct = (b / t * 100) if t else 0
        tot += t
        totbad += b
        flag = '  <== 有问题' if b > 0 else ''
        print('%-46s %8d %8d %6.1f%%%s' % (name, t, b, pct, flag))
    print('\n合计：%d 个面，其中退化 %d 个（%.1f%%）' % (tot, totbad, (totbad / tot * 100) if tot else 0))


if __name__ == '__main__':
    main(sys.argv[1])
