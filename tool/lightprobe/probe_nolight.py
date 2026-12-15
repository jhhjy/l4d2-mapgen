# -*- coding: utf-8 -*-
"""
R560：按材质统计 BSP 里的面，检查 lightmap 是否存在（判"SURF_NOLIGHT / 光图缺失"）。

dface 56 字节布局（已核对 lump 7 长度 902104 / 56 = 16109 个面）
    0  planenum        ushort
    2  side            byte
    4  onnode          int
    8  firstedge       int
   12  numedges        short
   14  texinfo         short
   16  dispinfo        short
   18  surfaceFogVolID short
   20  styles[4]       byte
   24  lightofs        int      ← -1 表示这张面没有 lightmap
   28  area            float
   32  LightmapTextureMinsInLuxels[0] int
   36  LightmapTextureMinsInLuxels[1] int
   40  LightmapTextureSizeInLuxels[0] int
   44  LightmapTextureSizeInLuxels[1] int
   48  origFace        int
   52  numPrims        ushort
   54  firstPrimID     ushort

用法
----
python probe_nolight.py <bsp> [材质名...]
不给材质名就打印全部材质的面数 / 无光图面数。
"""
import struct
import sys
from collections import Counter


def read_lumps(data):
    out = {}
    for i in range(64):
        ver, ofs, ln = struct.unpack_from('<3i', data, 8 + i * 16)
        if ofs <= 0 or ln <= 0 or ofs + ln > len(data):
            out[i] = (0, 0)
        else:
            out[i] = (ofs, ln)
    return out


def main():
    path = sys.argv[1]
    want = set(sys.argv[2:])
    data = open(path, 'rb').read()
    L = read_lumps(data)

    # 材质名：lump 43 是名字偏移表、44 是字符串池
    so, sn = L[43]
    do, dn = L[44]
    pool = data[do:do + dn]
    names = []
    for i in range(sn // 4):
        off = struct.unpack_from('<i', data, so + i * 4)[0]
        end = pool.find(b'\x00', off)
        names.append(pool[off:end].decode('utf-8', 'replace'))

    # texdata -> nameStringTableID
    o, n = L[2]
    tex_name = [struct.unpack_from('<i', data, o + i * 32 + 12)[0] for i in range(n // 32)]

    # texinfo -> texdata
    o, n = L[6]
    ti_texdata = [struct.unpack_from('<i', data, o + i * 72 + 68)[0] for i in range(n // 72)]
    print('texinfo %d 条，texdata %d 条，材质名 %d 条' % (len(ti_texdata), len(tex_name), len(names)))

    o, n = L[7]
    nface = n // 56
    print('面 %d 个' % nface)

    cnt = Counter()
    nolight = Counter()
    luxels = {}
    for i in range(nface):
        b = o + i * 56
        texinfo = struct.unpack_from('<h', data, b + 14)[0]
        lightofs = struct.unpack_from('<i', data, b + 24)[0]
        sx, sy = struct.unpack_from('<2i', data, b + 40)
        if not (0 <= texinfo < len(ti_texdata)):
            cnt['<坏 texinfo>'] += 1
            continue
        td = ti_texdata[texinfo]
        if not (0 <= td < len(tex_name)):
            cnt['<坏 texdata>'] += 1
            continue
        ni = tex_name[td]
        mat = names[ni] if 0 <= ni < len(names) else '<坏名>'
        cnt[mat] += 1
        if lightofs < 0:
            nolight[mat] += 1
            luxels.setdefault(mat, []).append((sx, sy))

    print()
    print('%-46s %6s %8s %8s' % ('材质', '面数', '无光图', '比例'))
    for mat, c in cnt.most_common(40 if not want else 999):
        if want and mat not in want:
            continue
        nl = nolight[mat]
        print('%-46s %6d %8d %7.1f%%' % (mat, c, nl, 100.0 * nl / c))
    return 0


if __name__ == '__main__':
    sys.exit(main())