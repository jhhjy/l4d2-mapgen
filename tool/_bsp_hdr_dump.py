# -*- coding: utf-8 -*-
# 用途：打印 BSP 头部与 lump 表原始数值，用来核对表项是否错位
# 不猜、不改，只如实输出读到的每个 int32，方便人工比对
import struct
import sys

p = sys.argv[1]
with open(p, "rb") as f:
    d = f.read(2048)

ident = d[0:4]
version = struct.unpack_from("<i", d, 4)[0]
rev = struct.unpack_from("<i", d, 8)[0]
print(f"ident={ident} version={version} mapRevision={rev}")
print("前 16 字节逐 int32:")
print([struct.unpack_from("<i", d, i)[0] for i in range(0, 16, 4)])

for base, label in ((8, "base=8 (v20 假设)"), (12, "base=12 (v21 假设)")):
    print(f"\n== {label} ==")
    for i in range(10):
        o, ln = struct.unpack_from("<ii", d, base + i * 8)
        print(f"  lump {i:2}: offset={o:>10}  length={ln:>10}")
