# -*- coding: utf-8 -*-
"""VTF 格式 0（RGBA8888）解码 + 统计，用于核对 station_sign 之类 UnlitGeneric 贴图。
用法: python vtf_rgba.py <vtf 路径> [输出 png]
"""
import struct
import sys

import numpy as np
from PIL import Image


def decode(path):
    raw = open(path, "rb").read()
    # VTF 7.x 头：magic(4) version(8) headerSize(4) width(2) height(2) flags(4) frames(2) firstFrame(2) ...
    magic, v0, v1 = struct.unpack_from("<4sII", raw, 0)
    hsize, w, h = struct.unpack_from("<IHH", raw, 12)
    fmt = struct.unpack_from("<I", raw, 52)[0]
    nframes, first_frame = struct.unpack_from("<HH", raw, 56)
    mips = raw[64]
    if fmt != 0:
        raise SystemExit("非格式 0（RGBA8888），fmt=%d" % fmt)
    # 只有单帧单 mip 的大图可用这种极简偏移：数据紧跟在头之后（hsize 对齐）
    off = hsize
    arr = np.frombuffer(raw, dtype=np.uint8, count=w * h * 4, offset=off).reshape(h, w, 4)
    # VTF 行序自下而上
    arr = arr[::-1]
    return arr, w, h, mips, nframes


if __name__ == "__main__":
    p = sys.argv[1]
    arr, w, h, mips, nframes = decode(p)
    rgb = arr[:, :, :3].astype(np.float32)
    a = arr[:, :, 3].astype(np.float32)
    lum = rgb.mean(axis=2)
    print("RGBA8888 %dx%d mips=%d frames=%d" % (w, h, mips, nframes))
    print("RGB mean=%6.2f std=%6.2f min=%3d max=%3d" % (lum.mean(), lum.std(), lum.min(), lum.max()))
    print("Alpha mean=%6.2f  α=0 占比 %.1f%%  α>200 占比 %.1f%%"
          % (a.mean(), (a < 5).mean() * 100, (a > 200).mean() * 100))
    if len(sys.argv) > 2:
        Image.fromarray(arr[:, :, :3].astype(np.uint8)).save(sys.argv[2])
        print("已导出", sys.argv[2])