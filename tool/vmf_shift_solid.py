# -*- coding: utf-8 -*-
"""把 VMF 里第 N 个 solid 的所有 z 坐标整体平移 dz，用于拆分共面重叠的楼板。

原理：vbsp 的 FindPortalSide 无法处理两个共面且重叠的固体笔刷
（"none of the brushes ... has CONTENTS_SOLID"）。把其中一块沿 Z 平移
1~3 units 即可解除共面，几何视觉上几乎无感。

用法：
  python vmf_shift_solid.py <vmf> <solid序号从1开始> <dz>
"""
import re
import shutil
import sys

PLANE_RE = re.compile(
    r'"plane"\s+"\(([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)\s+'
    r'\(([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)\s+'
    r'\(([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)"'
)


def iter_blocks(txt):
    """返回 (start, end, body)，按括号配对切 solid 块。"""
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


def main(path, idx, dz):
    raw = open(path, 'rb').read()
    txt = raw.decode('utf-8', 'replace')

    target = None
    cnt = 0
    for a, b, body in iter_blocks(txt):
        cnt += 1
        if cnt == idx:
            target = (a, b, body)
            break
    if target is None:
        raise SystemExit('solid #%d not found (total=%d)' % (idx, cnt))

    a, b, body = target

    def repl(m):
        g = list(m.groups())
        for k in (2, 5, 8):  # 三个点的 z 分量
            g[k] = fmt(float(g[k]) + dz)
        return '"plane" "(%s %s %s) (%s %s %s) (%s %s %s)"' % tuple(g)

    new_body = PLANE_RE.sub(repl, body)
    if new_body == body:
        raise SystemExit('no plane changed in solid #%d' % idx)

    new_txt = txt[:a] + new_body + txt[b:]
    shutil.copy2(path, path + '.bak-shift')
    open(path, 'wb').write(new_txt.encode('utf-8'))
    print('ok: solid #%d  z %+g  (%d -> %d bytes)' % (idx, dz, len(raw), len(new_txt.encode('utf-8'))))


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), float(sys.argv[3]))
