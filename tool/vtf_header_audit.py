# -*- coding: utf-8 -*-
"""VTF 头部体检：读格式/尺寸/mip，判断法线图编码是否与 VMT 的 $ssbump 口径匹配"""
import struct
import os
import glob
import sys

FMT = {0: "RGBA8888", 1: "ABGR8888", 2: "RGB888", 3: "BGR888", 4: "RGB565", 5: "I8",
       6: "IA88", 7: "P8", 11: "ARGB8888", 12: "BGRA8888", 13: "DXT1", 14: "DXT3",
       15: "DXT5", 16: "BGRX8888", 17: "BGR565", 18: "BGRX5551", 19: "BGRA4444",
       20: "DXT1_ONEBITALPHA", 21: "BGRA5551", 22: "UV88", 23: "UVWQ8888",
       24: "RGBA16161616F", 25: "RGBA16161616", 26: "UVLX8888"}

root = sys.argv[1] if len(sys.argv) > 1 else r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map"
for f in sorted(glob.glob(os.path.join(root, "*.vtf"))):
    d = open(f, "rb").read(80)
    vmaj, vmin = struct.unpack("<II", d[4:12])
    w, h = struct.unpack("<HH", d[16:20])
    fmt = FMT.get(struct.unpack("<I", d[52:56])[0], "?")
    mips = d[56]
    size = os.path.getsize(f)
    print(f"{os.path.basename(f):26s} v{vmaj}.{vmin} {w}x{h} fmt={fmt:18s} mips={mips:2d} {size/1024:.0f}KB")