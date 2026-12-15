# -*- coding: utf-8 -*-
"""核对两件事（上一版脚本按 'cam+dir' 取数会取到"最后一台同区块机位"，结论无效，这里改为按坐标键）：

1) bsp 实体 lump 里到底有多少 light 实体、有没有我那 3 盏补光的 origin（用多种写法兜底匹配）；
2) 同一坐标机位在 pin25 与 pin29 的亮度对比（按 filename 里的 x/y 精确配对）。

用法: python cmp_by_coord.py <bsp> <pin25 目录> <pin29 目录>
"""
import glob
import json
import os
import re
import struct
import sys

ORIGIN_RE = re.compile(r'"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"')


def read_lump0(bsp_path):
    with open(bsp_path, 'rb') as fh:
        head = fh.read(1036)
    lumps = struct.unpack('<64i', head[8:8 + 256])
    off, ln = lumps[0], lumps[1]
    with open(bsp_path, 'rb') as fh:
        fh.seek(off)
        return fh.read(ln).decode('latin-1', 'replace')


def rows_of(d):
    j = os.path.join(d, 'all250.json')
    if not os.path.isfile(j):
        return []
    data = json.load(open(j, encoding='utf-8'))
    return data['rows'] if isinstance(data, dict) else data


def key_of(row):
    """从文件名里抠出 <区块>_<方向>_<x>_<y>_<z>_<中文向>.png 的 x,y（取整到 0.1u）。"""
    parts = row['file'].split('_')
    try:
        x, y = float(parts[-4]), float(parts[-3])
    except (ValueError, IndexError):
        return None
    return (round(x, 1), round(y, 1), parts[-1].replace('.png', ''))


def main():
    bsp, d25, d29 = sys.argv[1], sys.argv[2], sys.argv[3]

    ent = read_lump0(bsp)
    print('实体 lump %d 字节' % len(ent))
    print('  classname 出现 %d 次' % ent.count('"classname"'))
    for cls in ('light', 'light_spot', 'light_environment'):
        print('  classname=="%s" 的行数 %d' % (cls, len(re.findall(r'"classname"\s+"%s"' % cls, ent))))
    origins = set()
    for m in ORIGIN_RE.finditer(ent):
        origins.add(tuple(round(float(v), 1) for v in m.groups()))
    print('  解析出 origin 共 %d 个' % len(origins))
    for probe in ((-2950.0, 875.0, 510.0), (3937.5, -4700.0, 544.7), (4450.0, -3937.5, 570.4)):
        near = [o for o in origins if abs(o[0] - probe[0]) < 2 and abs(o[1] - probe[1]) < 2]
        print('  补光点位 %s → 同 x/y 的实体 origin %d 个 %s' % (
            probe, len(near), near[:3]))

    print()
    a = {}
    for d in sorted(glob.glob(os.path.join(d25, 'pin25_216_*'))):
        for r in rows_of(d):
            k = key_of(r)
            if k:
                a[k] = r['mean']
    b = {}
    for r in rows_of(d29):
        k = key_of(r)
        if k:
            b[k] = r['mean']

    print('同坐标对比（pin25 → pin29）')
    print('  %-26s %8s %8s %8s' % ('坐标/方向', 'pin25', 'pin29', 'Δ'))
    common = sorted(set(a) & set(b))
    for k in common:
        print('  (%8.1f,%8.1f) %-2s %8.2f %8.2f %+8.2f' % (
            k[0], k[1], k[2], a[k], b[k], b[k] - a[k]))
    print('  共 %d 张可比' % len(common))
    if common:
        print('  平均 Δ %+.2f' % (sum(b[k] - a[k] for k in common) / len(common)))
    return 0


if __name__ == '__main__':
    sys.exit(main())