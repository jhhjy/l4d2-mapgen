# -*- coding: utf-8 -*-
"""两件事：
1) 读 BSP 的实体 lump（lump 0），确认 pin29 里新加的 3 盏补光是否真的进了 bsp；
   VMF 里追加在文件末尾的实体如果解析位置不对，vbsp 会静默丢掉——必须回读 bsp 才算数。
2) 把同一台机位在 pin25（216 全量）与 pin29（诊断 24 张）的亮度并排列出来，看变量到底起没起效。

用法: python check_fill_and_delta.py <bsp> <shots_v6 根目录>
"""
import glob
import json
import os
import struct
import sys


def read_lump0(bsp_path):
    with open(bsp_path, 'rb') as fh:
        head = fh.read(1036)
    ident, ver = struct.unpack('<4sI', head[:8])
    lumps = struct.unpack('<64i', head[8:8 + 256])
    off, ln = lumps[0], lumps[1]
    with open(bsp_path, 'rb') as fh:
        fh.seek(off)
        return ident, ver, fh.read(ln).decode('latin-1', 'replace')


def main():
    bsp = sys.argv[1]
    root = sys.argv[2]
    ident, ver, ent = read_lump0(bsp)
    print('bsp %s  ident=%s ver=%d  实体块 %d 字节' % (
        os.path.basename(bsp), ident, ver, len(ent)))
    print('  light 实体 %d 个' % ent.count('"classname" "light"'))
    print('  含 _distance 900 的 %d 个' % ent.count('"_distance" "900"'))
    for probe in ('-2950.0 875.0 510.0', '3937.5 -4700.0 544.7', '4450.0 -3937.5 570.4'):
        hit = probe in ent
        # 取整写法兜底
        alt = ' '.join(['%g' % float(v) for v in probe.split()])
        print('  补光 origin %-24s 在 bsp 里：%s（取整写法 %s）' % (
            probe, hit, alt in ent))

    # 亮度对比
    def load(pat):
        out = {}
        for d in glob.glob(os.path.join(root, pat)):
            j = os.path.join(d, 'all250.json')
            if not os.path.isfile(j):
                continue
            data = json.load(open(j, encoding='utf-8'))
            rows = data['rows'] if isinstance(data, dict) else data
            for r in rows:
                if 'cam' not in r:
                    continue
                out.setdefault(r['cam'], {})[r['dir']] = r['mean']
        return out

    a = load('pin25_216_*')
    b = load('pin29_diag')
    print()
    print('机位/方向   pin25    pin29    Δ')
    keys = ['D2_f', 'D2_b', 'D2_l', 'D2_r', 'D2_d', 'D2_u',
            'D4_b', 'D4_f', 'D4_d', 'D6_b', 'D6_f', 'D6_d',
            'D1_b', 'D1_f', 'D1_r']
    dirname = {'b': '后', 'f': '前', 'l': '左', 'r': '右', 'd': '下', 'u': '上'}
    for k in keys:
        cam, dd = k.rsplit('_', 1)
        va = a.get(k, {}).get(dirname[dd])
        vb = b.get(k, {}).get(dirname[dd])
        if va is None or vb is None:
            continue
        print('  %-6s %6.2f  %6.2f  %+6.2f' % (k, va, vb, vb - va))
    return 0


if __name__ == '__main__':
    sys.exit(main())