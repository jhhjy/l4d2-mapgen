# -*- coding: utf-8 -*-
"""扫 VMF 里的巨型笔刷：按 AABB 体积排序，标出包住指定坐标的嫌疑。

用法：
  python brush_audit.py <vmf> [x y z]
  例：python brush_audit.py ..\maps\campaign\skyscraper_c3.vmf "-1062" "-1024" "1458"
"""
import re
import sys


def iter_solid_blocks(txt):
    """按括号配对切出每个 solid { ... } 块（不依赖 srctools，避免它丢顶点）。"""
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
        yield txt[i:j], txt[j:k + 1]
        pos = k + 1


# VMF 每个 side 的平面用三个点定义，这三点都落在笔刷边界上
PLANE_RE = re.compile(
    r'"plane"\s+"\(([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)\s+'
    r'\(([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)\s+'
    r'\(([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)"'
)


def main(path, qx=None, qy=None, qz=None):
    txt = open(path, encoding='utf-8', errors='replace').read()
    brushes = []
    idx = 0
    for _head, body in iter_solid_blocks(txt):
        idx += 1
        xs, ys, zs = [], [], []
        for m in PLANE_RE.finditer(body):
            g = [float(v) for v in m.groups()]
            xs += [g[0], g[3], g[6]]
            ys += [g[1], g[4], g[7]]
            zs += [g[2], g[5], g[8]]
        if not xs:
            continue
        bb = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
        vol = max(0.0, bb[3] - bb[0]) * max(0.0, bb[4] - bb[1]) * max(0.0, bb[5] - bb[2])
        brushes.append((idx, bb, vol, len(body)))

    print("vmf  = %s" % path)
    print("总 solid = %d" % len(brushes))

    print("\n== 体积 top 25 ==")
    for i, bb, vol, ln in sorted(brushes, key=lambda t: -t[2])[:25]:
        print("#%-5d x[%8.0f,%8.0f] y[%8.0f,%8.0f] z[%8.0f,%8.0f]  span=%5.0f×%5.0f×%5.0f vol=%.3g"
              % (i, bb[0], bb[3], bb[1], bb[4], bb[2], bb[5],
                 bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2], vol))

    if qx is not None:
        print("\n== 包住查询点 (%.0f, %.0f, %.0f) 的 solid ==" % (qx, qy, qz))
        hit = [b for b in brushes
               if b[1][0] <= qx <= b[1][3] and b[1][1] <= qy <= b[1][4] and b[1][2] <= qz <= b[1][5]]
        for i, bb, vol, _ln in sorted(hit, key=lambda t: -t[2])[:12]:
            print("#%-5d x[%8.0f,%8.0f] y[%8.0f,%8.0f] z[%8.0f,%8.0f] vol=%.3g"
                  % (i, bb[0], bb[3], bb[1], bb[4], bb[2], bb[5], vol))
        print("命中数量 =", len(hit))


if __name__ == '__main__':
    p = sys.argv[1]
    if len(sys.argv) >= 5:
        main(p, float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]))
    else:
        main(p)
