# -*- coding: utf-8 -*-
"""列出某点附近（球形半径）所有 brush solid 的包围盒与材质，用于定位"门洞被哪两笔墙夹成 40u"。

用法: python brushes_near.py <vmf> <x> <y> <z> [半径u]
"""
import re
import sys

SOLID_RE = re.compile(r'(?m)^\tsolid\s*\n\t\{')


def main():
    vmf = sys.argv[1]
    cx, cy, cz = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    rad = float(sys.argv[5]) if len(sys.argv) > 5 else 120.0

    text = open(vmf, 'rb').read().decode('latin-1')
    lines = text.split('\n')

    hits = []
    i = 0
    n = len(lines)
    while i < n:
        if lines[i].strip() == 'solid':
            # 找配平块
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
            # 取所有 plane 的三个点，算 bbox
            pts = []
            for m in re.finditer(r'\(\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\)', block):
                pts.append((float(m.group(1)), float(m.group(2)), float(m.group(3))))
            if pts:
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                zs = [p[2] for p in pts]
                bb = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
                # 粗判：包围盒与球相交
                dx = max(bb[0] - cx, 0, cx - bb[3])
                dy = max(bb[1] - cy, 0, cy - bb[4])
                dz = max(bb[2] - cz, 0, cz - bb[5])
                if (dx * dx + dy * dy + dz * dz) <= rad * rad:
                    mat = re.search(r'"material"\s+"([^"]+)"', block)
                    hits.append((bb, mat.group(1) if mat else '?', len(pts)))
            i = j + 1
        else:
            i += 1

    print('命中 solid %d 笔（半径 %.0f u）' % (len(hits), rad))
    for bb, mat, np_ in sorted(hits, key=lambda t: t[0][2]):
        print('  bbox x[%8.1f,%8.1f] y[%8.1f,%8.1f] z[%8.1f,%8.1f]  %-28s 面点 %d' % (
            bb[0], bb[3], bb[1], bb[4], bb[2], bb[5], mat, np_))
    return 0


if __name__ == '__main__':
    sys.exit(main())