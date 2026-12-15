# -*- coding: utf-8 -*-
"""正确版 BSP 实体读取（上一版把 header 当成 1036 字节，是错的）。

BSP v21 header：ident[4] + version[4] + 64 个 lump 描述（每个 8 字节：fileofs,filelen）
= 4 + 4 + 512 = 520 字节。

用法: python bsp_entities.py <bsp> [关键词]
"""
import re
import struct
import sys


def read_lump(bsp_path, index):
    with open(bsp_path, 'rb') as fh:
        head = fh.read(520)
        lumps = struct.unpack('<128i', head[8:8 + 512])
        off, ln = lumps[index * 2], lumps[index * 2 + 1]
        if ln == 0:
            return b''
        fh.seek(off)
        return fh.read(ln)


def main():
    bsp = sys.argv[1]
    kw = sys.argv[2] if len(sys.argv) > 2 else ''
    ent = read_lump(bsp, 0).decode('latin-1', 'replace')
    print('实体 lump %d 字节，classname %d 个' % (len(ent), ent.count('"classname"')))
    for cls in ('light', 'light_spot', 'light_environment'):
        print('  %-18s %d' % (cls, len(re.findall(r'"classname"\s+"%s"' % cls, ent))))
    origins = [(round(float(a), 1), round(float(b), 1), round(float(c), 1))
               for a, b, c in re.findall(r'"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"', ent)]
    print('  origin 共 %d 个' % len(origins))
    if kw:
        hits = [o for o in origins if kw in ('%g,%g,%g' % o) or kw in ('%.1f,%.1f,%.1f' % o)]
        print('  关键词 %s 命中 %d：%s' % (kw, len(hits), hits[:5]))
    # 关键补光点位核对
    for probe in ((-3070.0, 875.0, 390.0), (-2830.0, 875.0, 390.0),
                  (3937.5, -4700.0, 544.7), (4450.0, -3937.5, 570.4),
                  (1812.5, 20.0, 508.0), (1812.5, 470.0, 508.0)):
        near = [o for o in origins if abs(o[0] - probe[0]) < 1.5 and abs(o[1] - probe[1]) < 1.5
                and abs(o[2] - probe[2]) < 1.5]
        print('  补光 %s → %s' % (probe, '在' if near else '不在'))
    return 0


if __name__ == '__main__':
    sys.exit(main())