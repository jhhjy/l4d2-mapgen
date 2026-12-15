#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R540-1 自测：解码 VTF（BGR888 + mip 链，自下而上）并报三个判据数。

判据（主代理裁定 R540-1）：
  - 全图 std 落在 25–35，std < 20 视为没做对，重来；
  - 平均亮度 75–90；
  - 另报 行均值 std / 列均值 std（旧版 3.87 / 0.29），用来确认"有结构"而不是"纯噪点"。
支持两种输入：
  1) 本仓库 buildVtf 产出的标准 VTF（VTF\\0 头，BGR888，带 mip）；
  2) 旧的畸形件（103 字节头 + 256×256 RGBA），用于对照。
"""
import struct
import sys

import numpy as np

FMT_BGR888 = 3
FMT_BGRA8888 = 12          # window_glass / shopfront 用的是这个（4 字节/px，BGRA 顺序）


def decode(path):
    d = open(path, "rb").read()
    if d[:4] == b"VTF\0":
        hsize = struct.unpack_from("<I", d, 12)[0]
        w, h = struct.unpack_from("<HH", d, 16)
        fmt = struct.unpack_from("<I", d, 52)[0]
        mips = d[56]
        bpp = {FMT_BGR888: 3, FMT_BGRA8888: 4}.get(fmt)
        if bpp is None:
            raise SystemExit(f"未覆盖的 VTF 格式（{fmt}），本脚本只处理 BGR888 / BGRA8888")
        # 数据自最小 mip 到最大 mip；最大 mip 位于末尾
        n = w * h * bpp
        raw = d[-n:]
        arr = np.frombuffer(raw, dtype=np.uint8).reshape(h, w, bpp)
        arr = arr[::-1]                      # 自下而上 → 自上而下
        rgb = arr[:, :, 2::-1].astype(np.float32)   # BGR(A) → RGB（前 3 通道反过来）
        return rgb, w, h, f"VTF7.4 {'BGR888' if bpp == 3 else 'BGRA8888'} {w}×{h} mips={mips}"
    # 畸形件：103 字节头 + 单级 RGBA 256×256
    px = np.frombuffer(d[103:103 + 256 * 256 * 4], dtype=np.uint8).reshape(256, 256, 4)
    return px[:, :, :3].astype(np.float32), 256, 256, "旧畸形件 103B头 + 256² RGBA"


def stats(rgb, w, h, tag):
    lum = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
    rows = lum.mean(axis=1)
    cols = lum.mean(axis=0)
    print(f"   {tag}")
    print(f"   mean={lum.mean():6.2f}   std={lum.std():6.2f}   min={lum.min():5.0f}  max={lum.max():5.0f}")
    print(f"   行均值 std={rows.std():6.2f}   列均值 std={cols.std():6.2f}")
    # 行间对比：相邻行均值差
    print(f"   行均值相邻 |Δ| 均值={np.abs(np.diff(rows)).mean():5.2f}   "
          f"列均值相邻 |Δ| 均值={np.abs(np.diff(cols)).mean():5.2f}")
    ok_std = 25 <= lum.std() <= 35
    ok_mean = 75 <= lum.mean() <= 90
    print(f"   判据：std∈[25,35] → {'PASS' if ok_std else 'FAIL'}；mean∈[75,90] → {'PASS' if ok_mean else 'FAIL'}"
          f"{'；std<20 直接判没做对' if lum.std() < 20 else ''}")
    return lum.std(), lum.mean()


if __name__ == "__main__":
    for p in sys.argv[1:]:
        rgb, w, h, tag = decode(p)
        print(f"{p}")
        stats(rgb, w, h, tag)