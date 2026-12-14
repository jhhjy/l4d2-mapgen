#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R535-9 P0：批量扫 BSP 的"光照为零"程度，用来隔离"是不是位移面版独有"

对每个 bsp 输出：lighting lump 零字节占比、有 lightmap 面的数量、avg<24 的纯黑面占比。
楔形版正常 → 位移面版黑 → 差异只在位移面地形，与材质/曝光/天空盒无关。
"""
import struct
import sys


def scan(path):
    d = open(path, "rb").read()
    n = len(d)
    L = {}
    for i in range(64):
        v = struct.unpack_from("<4i", d, 8 + i * 16)
        ofs, ln = v[1], v[2]
        L[i] = (ofs, ln) if 0 < ofs and 0 <= ofs + ln <= n else (0, 0)
    lo, ln = L[8]
    if ln == 0:
        return None
    light = d[lo:lo + ln]
    zero = 100.0 * light.count(0) / ln
    o, nf = L[7]
    lit = black = 0
    tot_bright = 0.0
    for i in range(nf // 56):
        b = o + i * 56
        lofs = struct.unpack_from("<i", d, b + 20)[0]
        sx, sy = struct.unpack_from("<ii", d, b + 36)
        if lofs < 0 or d[b + 16] == 255:
            continue
        cnt = (sx + 1) * (sy + 1)
        if lofs + cnt * 4 > len(light):
            continue
        step = max(1, cnt // 32)
        tot = 0
        for k in range(0, cnt, step):
            tot += light[lofs + k * 4] + light[lofs + k * 4 + 1] + light[lofs + k * 4 + 2]
        avg = tot / ((cnt // step or 1) * 3.0)
        lit += 1
        tot_bright += avg
        if avg < 24:
            black += 1
    return zero, lit, black, (tot_bright / lit if lit else 0)


def main(paths):
    print(f"  {'bsp':<44}{'lighting零':>10}{'面数':>8}{'黑面占比':>10}{'平均亮度':>9}")
    for p in paths:
        try:
            r = scan(p)
        except Exception as e:
            print(f"  {p:<44} 读取失败 {e}")
            continue
        if r is None:
            print(f"  {p:<44} 无光照 lump（未跑 vrad）")
            continue
        zero, lit, black, avg = r
        print(f"  {p.split(chr(92))[-2]+chr(92)+p.split(chr(92))[-1]:<44}"
              f"{zero:>9.1f}%{lit:>8}{100.0*black/max(lit,1):>9.1f}%{avg:>9.1f}")
    return 0


if __name__ == "__main__":
    base = r"D:\L4D2_Work\_r526\pending"
    default = [
        base + r"\_r533_medium\golden_medium.bsp",
        base + r"\_r534_wedge_base\golden_medium.bsp",
        base + r"\_r534_wedge_fix\golden_medium.bsp",
        base + r"\_r534_medium\golden_medium.bsp",
        base + r"\_r534_amb\golden_medium_amb.bsp",
        base + r"\_r534_nodisp\golden_medium_nodisp.bsp",
    ]
    sys.exit(main(sys.argv[1:] or default))