# -*- coding: utf-8 -*-
"""全局共面楼板扫描 / 批量错开。

问题：vbsp 的 FindPortalSide 无法处理两个共面且 XY 重叠的固体笔刷，
表现为 "none of the brushes ... has CONTENTS_SOLID"。多层楼板叠在一起时高发。

做法：
  1. 解析所有 solid 的 AABB（用 side 的 plane 三点近似，凸体上等价）。
  2. 只挑"薄板"：Z 厚度 <= 40 units 且水平面积 >= 50 m²（≈ 77500 units²）。
  3. 按 Z 区间完全一致 + XY 交集分组。
  4. 组内除第一块外，依次 Z +2 / +4 / +6 ... 解除共面。

用法：
  python vmf_fix_coplanar.py <vmf> [--apply]
  不带 --apply 只报告，不写文件。
"""
import re
import shutil
import sys

PLANE_RE = re.compile(
    r'"plane"\s+"\(([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)\s+'
    r'\(([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)\s+'
    r'\(([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)"'
)

THICK_MAX = 40.0      # 薄板最大厚度（units）
AREA_MIN = 77500.0    # 最小水平面积（units²，约 50 m²）
ZTOL = 0.5            # Z 区间相等的容差


def iter_blocks(txt):
    pos = 0
    n = len(txt)
    while True:
        i = txt.find('solid', pos)
        if i < 0:
            break
        j = txt.find('{', i)
        if j < 0:
            break
        depth = 0
        k = j
        while k < n:
            c = txt[k]
            if c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    break
            k += 1
        yield i, k + 1, txt[i:k + 1]
        pos = k + 1


def fmt(v):
    s = '%.6f' % v
    s = s.rstrip('0').rstrip('.')
    return s if s not in ('', '-0') else '0'


def scan(txt):
    brushes = []
    idx = 0
    for a, b, body in iter_blocks(txt):
        idx += 1
        xs, ys, zs = [], [], []
        for m in PLANE_RE.finditer(body):
            g = [float(v) for v in m.groups()]
            xs += [g[0], g[3], g[6]]
            ys += [g[1], g[4], g[7]]
            zs += [g[2], g[5], g[8]]
        if not xs:
            continue
        brushes.append({
            'idx': idx, 'a': a, 'b': b, 'body': body,
            'bb': (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)),
        })
    return brushes


def xy_area(bb):
    return max(0.0, bb[3] - bb[0]) * max(0.0, bb[4] - bb[1])


def xy_intersect(p, q):
    w = min(p['bb'][3], q['bb'][3]) - max(p['bb'][0], q['bb'][0])
    h = min(p['bb'][4], q['bb'][4]) - max(p['bb'][1], q['bb'][1])
    return w > 0 and h > 0, w, h


def main(path, apply=False):
    txt = open(path, 'rb').read().decode('utf-8', 'replace')
    brushes = scan(txt)
    print('总 solid = %d' % len(brushes))

    plates = [b for b in brushes
              if (b['bb'][5] - b['bb'][2]) <= THICK_MAX and xy_area(b['bb']) >= AREA_MIN]
    print('薄板候选 = %d（Z厚<=%.0f 且面积>=%.0f units²）' % (len(plates), THICK_MAX, AREA_MIN))

    # 分组：Z 区间一致 + XY 有交集
    used = [False] * len(plates)
    groups = []
    for i in range(len(plates)):
        if used[i]:
            continue
        g = [i]
        used[i] = True
        p = plates[i]
        for j in range(i + 1, len(plates)):
            if used[j]:
                continue
            q = plates[j]
            if (abs(q['bb'][2] - p['bb'][2]) <= ZTOL and
                    abs(q['bb'][5] - p['bb'][5]) <= ZTOL):
                ok, w, h = xy_intersect(p, q)
                if ok and w * h > 10000:   # 交集面积 > 10 m² 才算真重叠
                    g.append(j)
                    used[j] = True
        if len(g) > 1:
            groups.append(g)

    print('共面重叠组 = %d，涉及 solid = %d'
          % (len(groups), sum(len(g) for g in groups)))

    shifts = []  # (idx, dz)
    for g in groups:
        members = sorted((plates[k] for k in g), key=lambda t: t['idx'])
        z0 = members[0]['bb'][2]
        sizes = ['#%d(%.0f×%.0f)' % (m['idx'],
                                     m['bb'][3] - m['bb'][0],
                                     m['bb'][4] - m['bb'][1]) for m in members]
        print('  Z=%.0f  %d 块: %s' % (z0, len(members), ' '.join(sizes)))
        for rank, m in enumerate(members[1:], 1):
            shifts.append((m['idx'], 2.0 * rank))

    if not shifts:
        print('\n没有需要错开的块。')
        return

    print('\n计划错开 %d 块（Z +2..+2N）' % len(shifts))

    if not apply:
        print('（dry-run，未写文件；加 --apply 执行）')
        return

    # 从后往前替换，避免偏移
    byidx = {b['idx']: b for b in brushes}
    out = txt
    for idx, dz in sorted(shifts, key=lambda t: -byidx[t[0]]['a']):
        b = byidx[idx]
        def repl(m, dz=dz):
            g = list(m.groups())
            for k in (2, 5, 8):
                g[k] = fmt(float(g[k]) + dz)
            return '"plane" "(%s %s %s) (%s %s %s) (%s %s %s)"' % tuple(g)
        new_body = PLANE_RE.sub(repl, b['body'])
        out = out[:b['a']] + new_body + out[b['b']:]

    shutil.copy2(path, path + '.bak-coplanar')
    open(path, 'wb').write(out.encode('utf-8'))
    print('已写入：%s（备份 %s.bak-coplanar）' % (path, path))
    print('字节：%d -> %d' % (len(txt), len(out)))


if __name__ == '__main__':
    main(sys.argv[1], '--apply' in sys.argv)
