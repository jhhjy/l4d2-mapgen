# -*- coding: utf-8 -*-
"""读 BSP 全部 lump（表项 16 字节：fileofs/filelen/version/fourCC），重点看 LDR/HDR 光照是否有数据。

【踩坑记录】Source 的 lump_t 是 16 字节（两个 int + version + fourCC），
表头 = ident[4] + version[4] + 64×16 = 1032 字节。按 8 字节表项读会得到一串 ofs=0 的假数据。

lump 8  = LIGHTING（LDR 光图）
lump 53 = LIGHTING_HDR（HDR 光图）

用法: python bsp_lumps.py <bsp>
"""
import struct
import sys

NAMES = {0: 'ENTITIES', 1: 'PLANES', 2: 'TEXDATA', 8: 'LIGHTING(LDR)', 53: 'LIGHTING_HDR',
         54: 'LEAF_AMB_HDR', 55: 'LEAF_AMB(LDR)'}


def main():
    p = sys.argv[1]
    with open(p, 'rb') as fh:
        head = fh.read(1032)
    ident, ver = struct.unpack('<4sI', head[:8])
    print('%s  ident=%s ver=%d  头部%d字节' % (p.split('\\')[-1], ident, ver, len(head)))
    lumps = []
    for i in range(64):
        base = 8 + i * 16
        ofs, ln, lver, fourcc = struct.unpack('<iii4s', head[base:base + 16])
        lumps.append((ofs, ln, lver, fourcc))
    for i, (ofs, ln, lver, fourcc) in enumerate(lumps):
        if ln:
            print('  lump %2d %-14s ofs=%9d len=%9d v=%d' % (
                i, NAMES.get(i, ''), ofs, ln, lver))
    print()
    print('  LDR 光照 %d 字节，HDR 光照 %d 字节' % (lumps[8][1], lumps[53][1]))
    return 0


if __name__ == '__main__':
    sys.exit(main())