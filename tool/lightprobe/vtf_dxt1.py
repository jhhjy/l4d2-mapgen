#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R540：补 DXT1 解码 —— window_glass / shopfront 是 vtex 编出来的 512×512 DXT1（格式 13, hsize 96），
不是 BGR888，所以此前一直没拿到它们的真实亮度（报告里那两个 72.5 / 165.3 是 R535 按错误偏移猜的）。

DXT1 规则（直接照规范实现）：
  每个 8 字节块 = c0(2B RGB565) + c1(2B RGB565) + 4B 的 16 个 2-bit 索引
  c0 > c1：4 色不透明（c2=2/3c0+1/3c1, c3=1/3c0+2/3c1）
  c0 <= c1：3 色 + 1 个透明（本脚本把透明按 alpha=0 处理，亮度仍参与统计）
"""
import struct
import sys

import numpy as np


def rgb565(v):
    r = ((v >> 11) & 0x1F) * 255 / 31
    g = ((v >> 5) & 0x3F) * 255 / 63
    b = (v & 0x1F) * 255 / 31
    return np.array([r, g, b], dtype=np.float32)


def decode_dxt1(data, w, h):
    bw, bh = w // 4, h // 4
    out = np.zeros((h, w, 3), dtype=np.float32)
    pos = 0
    for by in range(bh):
        for bx in range(bw):
            c0, c1, bits = struct.unpack_from("<HHI", data, pos)
            pos += 8
            p0, p1 = rgb565(c0), rgb565(c1)
            if c0 > c1:
                pal = [p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3]
            else:
                pal = [p0, p1, (p0 + p1) / 2, np.zeros(3, dtype=np.float32)]
            for i in range(16):
                idx = (bits >> (2 * i)) & 0x3
                yy, xx = by * 4 + i // 4, bx * 4 + i % 4
                out[yy, xx] = pal[idx]
    return out


def main():
    for p in sys.argv[1:]:
        d = open(p, "rb").read()
        if d[:4] != b"VTF\0":
            print(p, "不是 VTF"); continue
        w, h = struct.unpack_from("<HH", d, 16)
        fmt = struct.unpack_from("<I", d, 52)[0]
        mips = d[56]
        if fmt != 13:
            print(p, f"格式 {fmt} 非 DXT1"); continue
        n = max(8, (w // 4) * (h // 4) * 8)
        rgb = decode_dxt1(d[-n:], w, h)[::-1]        # 自下而上 → 自上而下
        lum = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
        print(f"{p.split(chr(92))[-1]}: DXT1 {w}×{h} mips={mips}")
        print(f"   mean={lum.mean():.2f}  std={lum.std():.2f}  min={lum.min():.0f}  max={lum.max():.0f}")
        print(f"   行均值 std={lum.mean(axis=1).std():.2f}  列均值 std={lum.mean(axis=0).std():.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())