# -*- coding: utf-8 -*-
"""
用途：对比官方 L4D2 地图与自建地图的 BSP 光照 lump 尺寸。

要判断的事：
    自建图 maze_alone 的 HDR 光照数据一直是 0（vrad 日志里 HDR lightdata 0/0），
    而 L4D2 默认按 HDR 渲染，缺 HDR 会导致引擎每次进图重算光照，
    表现为连续几次截图亮度乱跳（130.18 / 30.32 / 212.16）。
    为了区分"这张图天生不支持 HDR"与"编译参数不对"，
    先量一下官方地图这两块 lump 到底有多大。

涉及的两个 lump（Source 引擎 BSP 格式）：
    LUMP_LIGHTING      = 8   LDR 光照数据
    LUMP_LIGHTING_HDR  = 53  HDR 光照数据

BSP 头格式（L4D2 特有，踩过坑）：
    char ident[4]("VBSP") + int version(=21) + int mapRevision + lump_t lumps[64]
    lump 表从 offset 12 开始，每个 lump_t 16 字节（fileofs, filelen, version, fourCC）
"""

import os
import struct
import sys

LUMP_LIGHTING = 8
LUMP_LIGHTING_HDR = 53

# 待对比的 BSP：自建图 + 几张开局官方图
TARGETS = [
    r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.bsp",
    r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\c1m1_hotel.bsp",
    r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\c2m1_highway.bsp",
]


def probe(path):
    """读一张 BSP 的 ident / version / revision 与两个光照 lump 的长度。"""
    if not os.path.exists(path):
        return "%s  ->  文件不存在" % os.path.basename(path)

    with open(path, "rb") as f:
        head = f.read(12)

    ident = head[0:4].decode("ascii", errors="replace")
    version = struct.unpack_from("<i", head, 4)[0]
    revision = struct.unpack_from("<i", head, 8)[0]

    out = {
        "name": os.path.basename(path),
        "size": os.path.getsize(path),
        "ident": ident,
        "version": version,
        "revision": revision,
    }

    with open(path, "rb") as f:
        data = f.read()

    # lump 表从 offset 12 开始
    for tag, idx in (("LDR", LUMP_LIGHTING), ("HDR", LUMP_LIGHTING_HDR)):
        ofs, length = struct.unpack_from("<ii", data, 12 + idx * 16)
        out[tag] = (ofs, length)

    return out


def main():
    for path in TARGETS:
        r = probe(path)
        if isinstance(r, str):
            print(r)
            continue
        print("%-22s %10d B  %s v%d rev%d" % (
            r["name"], r["size"], r["ident"], r["version"], r["revision"]))
        print("    LDR lighting lump  ofs=%-9d len=%d" % r["LDR"])
        print("    HDR lighting lump  ofs=%-9d len=%d" % r["HDR"])
        print("")
    return 0


if __name__ == "__main__":
    sys.exit(main())
