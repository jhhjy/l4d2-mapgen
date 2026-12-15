# -*- coding: utf-8 -*-
"""
R560 定点调光器：把指定点附近（3D 半径内）的原始灯按比例调暗，其它灯一律不动。

为什么需要它
------------
`D1_01下`（俯视地面）在 pin8 是 139.2 / 0.54%，加了 453 盏补光后变成 230.0 / 34.84%。
主代理核算过：这个地面点 700u 内的灯 pin8 与 pin13 是同一批 13 盏，直接照度都是 492.0，
一位不差——**地面上没有任何新灯直照**，抬升来自全图间接光。

而 453 盏灯的亮度从 70 砍到 35（pin16），`D1_01下` 只从 230.0 掉到 217.0；
射程从 350 砍到 150 时，同一点的地面 lightmap 读数一模一样（147.0）。
**两个全局杠杆都推不动它**，说明"补光提升全图间接光"这条路对内城俯视图是死结。

那就换思路：问题不在新灯，而在**这片院子本来就被原灯照得过亮**。
D1_01 地面 492 的直接照度，主要来自 144@41u、117@81u 和四盏 81@900（155~172u）。
把这批原灯按比例调暗，才是对症的。

安全性
------
- 只调 3D 距离 <= --radius 的灯，改 `_light` 第 4 分量，保留 RGB
- 落盘前断言：改动盏数 = 预期、light 总数不变、花括号配平

用法
----
python dim_near.py <in.vmf> <out.vmf> --x -1037.5 --y -1862.5 --z 503 --radius 300 --factor 0.6 [--expect 7]
"""
import hashlib
import math
import re
import sys


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]

    def arg(name, default=None, cast=float):
        return cast(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default

    px, py, pz = arg('--x'), arg('--y'), arg('--z')
    rad = arg('--radius', 300.0)
    factor = arg('--factor', 0.6)
    expect = arg('--expect', None, int)

    text = open(src, 'rb').read().decode('latin-1')
    hit = [0]
    report = []

    def repl(m):
        blk = m.group(0)
        if '"classname" "light"' not in blk:
            return blk
        om = re.search(r'"origin"\s+"(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)"', blk)
        lm = re.search(r'("_light"\s+)"([^"]*)"', blk)
        if not om or not lm:
            return blk
        o = (float(om.group(1)), float(om.group(2)), float(om.group(3)))
        if math.dist(o, (px, py, pz)) > rad:
            return blk
        parts = lm.group(2).split()
        if len(parts) != 4:
            return blk
        old = float(parts[3])
        new = max(1, int(round(old * factor)))
        hit[0] += 1
        report.append((math.dist(o, (px, py, pz)), o, old, new))
        body = '%s"%s %s %s %d"' % (lm.group(1), parts[0], parts[1], parts[2], new)
        return blk[:lm.start()] + body + blk[lm.end():]

    out = re.sub(r'entity\s*\{.*?\n\}', repl, text, flags=re.S)

    print('半径 %.0fu 内调暗 %d 盏（系数 %.2f）' % (rad, hit[0], factor))
    for d, o, old, new in sorted(report):
        print('   距 %6.1fu  (%8.1f,%8.1f,%8.1f)  %4.0f → %4.0f' % (d, o[0], o[1], o[2], old, new))

    before_light = text.count('"classname" "light"')
    after_light = out.count('"classname" "light"')
    brace_ok = out.count('{') == out.count('}')
    ok = (before_light == after_light) and brace_ok and (expect is None or hit[0] == expect)

    print('light 数 %d → %d   花括号 %s' % (before_light, after_light, 'OK' if brace_ok else 'FAIL'))
    if not ok:
        print('断言未通过，不落盘。')
        return 4

    open(dst, 'wb').write(out.encode('latin-1'))
    print('已写入', dst)
    print('大小   =', len(out.encode('latin-1')))
    print('sha256 =', sha256_of(dst))
    return 0


if __name__ == '__main__':
    sys.exit(main())