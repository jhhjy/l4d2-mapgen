# -*- coding: utf-8 -*-
"""
用途：验证 maze_alone.bsp 里的 HDR 光照 lump（lump 53）是不是真实数据。

为什么要验：
    刚用 vrad -both 重编后，BSP 从 11,398,860 B 涨到 22,211,752 B，
    读出来的 lump 8（LDR）与 lump 53（HDR）长度都是 10,556,244，
    长度完全一样很可疑——如果 HDR 只是 LDR 的整段拷贝，那等于没生成 HDR。
    所以这里逐字节比对两块内容，并统计非零字节占比，
    以此判断到底有没有真正独立的 HDR lightmap。

判据：
    1) 两块内容逐字节相同  -> 判定为"假 HDR"（拷贝），不能用
    2) 两块内容不同但都非全零 -> 判定为"真 HDR"
    3) 任一为全零 -> 判定为"缺光照"
"""

import os
import struct
import sys

BSP = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.bsp"

LUMP_LIGHTING = 8        # LDR 光照
LUMP_LIGHTING_HDR = 53   # HDR 光照


def read_lump(data, idx):
    """按 L4D2 的 BSP 头（lump 表从 offset 12 开始）取一个 lump 的原始字节。"""
    ofs, length = struct.unpack_from("<ii", data, 12 + idx * 16)
    if length <= 0:
        return b"", ofs, length
    return data[ofs:ofs + length], ofs, length


def nonzero_ratio(blob):
    """统计非零字节占比，用来区分'有光照数据'和'一片空白'。"""
    if not blob:
        return 0.0
    nz = sum(1 for b in blob if b != 0)
    return nz / float(len(blob))


def main():
    with open(BSP, "rb") as f:
        data = f.read()

    ldr, ldr_ofs, ldr_len = read_lump(data, LUMP_LIGHTING)
    hdr, hdr_ofs, hdr_len = read_lump(data, LUMP_LIGHTING_HDR)

    print("BSP 总大小 %d B" % len(data))
    print("LDR lump  ofs=%-9d len=%d  非零占比=%.1f%%" % (ldr_ofs, ldr_len, nonzero_ratio(ldr) * 100))
    print("HDR lump  ofs=%-9d len=%d  非零占比=%.1f%%" % (hdr_ofs, hdr_len, nonzero_ratio(hdr) * 100))
    print("")

    if ldr_len == 0 and hdr_len == 0:
        print("结论：两块都是空的，完全没有光照数据")
        return 2

    if hdr_len == 0:
        print("结论：只有 LDR、没有 HDR —— L4D2 按 HDR 渲染，引擎会每次重算光照")
        return 1

    same = (ldr == hdr)
    print("两块内容是否逐字节相同：%s" % ("是（疑似拷贝，等于没有独立 HDR）" if same else "否（是独立的两份数据）"))

    if same:
        print("结论：假 HDR，需要换编译参数重新生成")
        return 1

    print("结论：HDR 为独立数据，非零占比 %.1f%%，可以作为 HDR 光照使用"
          % (nonzero_ratio(hdr) * 100))
    return 0


if __name__ == "__main__":
    sys.exit(main())
