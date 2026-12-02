# -*- coding: utf-8 -*-
"""把旧 BSP 的光照/PVS lump 移植到新 BSP（世界几何未变时安全）。
用法：python bsp_transplant_lumps.py 旧.bsp 新.bsp 输出.bsp
只换 VIS/LIGHT/LIGHT_HDR/WORLDLIGHTS/WORLDLIGHTS_HDR/LEAF_AMBIENT/LEAF_AMBIENT_INDEX，保留新 ENT。
"""
import struct
import sys
from pathlib import Path

OLD, NEW, OUT = map(Path, sys.argv[1:4])
HEADER_SIZE = 12 + 64 * 16
# Source BSP lump 索引
LUMPS = {4: "VIS", 8: "LIGHT", 53: "LIGHT_HDR", 54: "WORLDLIGHTS", 55: "WORLDLIGHTS_HDR",
         56: "LEAF_AMBIENT", 58: "LEAF_AMBIENT_INDEX"}
TARGET = [4, 8, 53, 54, 55, 56, 58]

def read(path):
    """读 BSP 头和全部 lump。"""
    data = path.read_bytes()
    if data[:4] != b"VBSP":
        raise ValueError(f"{path} 不是 VBSP")
    lumps = []
    for i in range(64):
        off, ln, ver, unc = struct.unpack_from("<iiii", data, 12 + i * 16)
        lumps.append({"off": off, "len": ln, "ver": ver, "unc": unc, "data": data[off:off + ln]})
    return lumps

old = read(OLD)
new = read(NEW)
for i in TARGET:
    if old[i]["len"] > 0:
        print(f"移植 {LUMPS[i]} {len(new[i]['data'])}B -> {old[i]['len']}B")
        new[i]["data"] = old[i]["data"]
# 按原顺序写出，lump 数据 4 字节对齐
out = bytearray(b"VBSP" + struct.pack("<i", 21) + struct.pack("<i", 0) + b"\0" * (64 * 16))
cursor = HEADER_SIZE
for i, lump in enumerate(new):
    pad = (-cursor) % 4
    out += b"\0" * pad
    cursor += pad
    struct.pack_into("<iiii", out, 12 + i * 16, cursor, len(lump["data"]), lump["ver"], lump["unc"])
    out += lump["data"]
    cursor += len(lump["data"])
OUT.write_bytes(out)
print(f"写出 {OUT} {len(out)}B")
