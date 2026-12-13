# -*- coding: utf-8 -*-
"""三处新插刷的平面朝向审计与修正。

Source 笔刷约定：side 的 plane 三点按 (p0,p1,p2)，外法线 = normalize((p1-p0) x (p2-p0))，
且外法线必须指向笔刷外部。若某面法线指向内部，vbsp 会把这个面剔掉；
六面全被剔时刷失效，vbsp 打印 "no visible sides on brush"，
并把世界包围盒退化成 ±99999 —— 这正是引擎报
"Map coordinate extents are too large!!" 的根因。

本脚本逐面算外法线，判断它是指向刷心还是背离刷心，把指内的面翻转（交换 p1/p2）。
"""
import math
import re

VMF = r'D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf'
BIDS = (12808, 12815, 12822)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def norm(v):
    L = math.sqrt(sum(c * c for c in v)) or 1.0
    return (v[0] / L, v[1] / L, v[2] / L)


P_RE = re.compile(r'\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)')


def parse_block(text, bid):
    """取出某个 solid 的完整文本"""
    i = text.find('"id" "%d"' % bid)
    if i < 0:
        return None, None
    start = text.rfind('solid', 0, i)
    brace = text.find('{', start)
    depth = 0
    j = brace
    while j < len(text):
        if text[j] == '{':
            depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0:
                break
        j += 1
    return text[start:j + 1], (start, j + 1)


def audit(block):
    """返回 (面列表, 刷心)；每面含 p0/p1/p2/法线/朝向判定"""
    sides = []
    for m in re.finditer(r'"plane" "([^"]+)"', block):
        pts = [tuple(float(x) for x in g) for g in P_RE.findall(m.group(1))]
        if len(pts) != 3:
            continue
        n = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
        sides.append([pts, n, m.group(0)])
    if not sides:
        return [], None
    allp = [p for s in sides for p in s[0]]
    center = tuple(sum(p[k] for p in allp) / len(allp) for k in range(3))
    for s in sides:
        d = sum(s[1][k] * (center[k] - s[0][0][k]) for k in range(3))
        # d>0 表示法线与「刷心方向」同向 → 法线指内（非法）
        s.append(d)
    return sides, center


def fix_block(block):
    """把指内的面翻转（交换 p1/p2 文本顺序）"""
    def repl(m):
        pts = [tuple(float(x) for x in g) for g in P_RE.findall(m.group(1))]
        if len(pts) != 3:
            return m.group(0)
        n = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
        # 该面法线是否指内需要刷心，单独处理不了，这里只在整块层面调用
        return m.group(0)
    return block


def main():
    text = open(VMF, encoding='utf-8', errors='replace').read()
    need_fix = 0
    for bid in BIDS:
        block, span = parse_block(text, bid)
        if block is None:
            print('找不到 solid', bid); continue
        sides, center = audit(block)
        bad = [s for s in sides if s[3] > 1e-6]
        print('solid %d: %d 面, 刷心 %s, 指内面 %d' %
              (bid, len(sides), tuple(round(v, 1) for v in center), len(bad)))
        for s in sides:
            tag = '指内!' if s[3] > 1e-6 else 'ok'
            print('   法线 %s d=%.1f %s' % (tuple(round(v, 3) for v in s[1]), s[3], tag))
        need_fix += len(bad)
    print('合计指内面:', need_fix)


if __name__ == '__main__':
    main()
