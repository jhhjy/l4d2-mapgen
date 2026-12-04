# -*- coding: utf-8 -*-
"""R381：把一个 BSP 的指定 lump 原样替换到另一个 BSP，并重建 BSP 文件。

用途：本轮六关重编后，内嵌 pak（lump40）里少了 stringtable_dictionary.dct
（这是游戏首次加载该图时引擎自己写进去的，新编译的 BSP 天然没有）。为了不让
交付物比上一版差（旧包 23,927,756 B → 新包 19,456,504 B，差额正是三关各 1.49 MB
的 dct），把备份 BSP 的 lump40 整块搬回新 BSP：材质、cubemap、dct 全部沿用已验证
的那一份，而世界几何与新实体仍然来自本轮编译。

替换后 BSP 长度会变，因此必须再用 r381_nav_resign.py 把 NAV 头 offset12 重签。

用法：python tool\\r381_bsp_lump_replace.py <源.bsp> <目标.bsp> <lump索引>
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

HEADER_SIZE = 12 + 64 * 16


def read_all(path: Path) -> tuple[bytearray, list[dict]]:
    """读 BSP 头 + 64 个 lump 的元信息与数据。"""
    data = path.read_bytes()
    if data[:4] != b"VBSP":
        raise ValueError(f"{path} 不是 VBSP")
    lumps = []
    for i in range(64):
        off, ln, ver, unc = struct.unpack_from("<iiii", data, 12 + i * 16)
        lumps.append({"ver": ver, "unc": unc, "data": data[off:off + ln] if ln > 0 else b""})
    return bytearray(data[:HEADER_SIZE]), lumps


def main() -> int:
    """替换指定 lump 并重写文件。"""
    if len(sys.argv) < 4:
        print("用法：python tool\\r381_bsp_lump_replace.py <源.bsp> <目标.bsp> <lump>")
        return 2
    src, dst, idx = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])

    _h1, src_lumps = read_all(src)
    head, dst_lumps = read_all(dst)
    old_len = len(dst_lumps[idx]["data"])
    new_data = src_lumps[idx]["data"]
    if not new_data:
        raise SystemExit(f"源 BSP 的 lump{idx} 为空，拒绝写入")
    dst_lumps[idx]["data"] = new_data
    print(f"lump{idx}: {old_len:,} B -> {len(new_data):,} B")

    # 按原顺序重写：先占位头，再逐 lump 4 字节对齐追加
    out = bytearray(b"VBSP" + struct.pack("<i", 21) + struct.pack("<i", 0) + b"\0" * (64 * 16))
    cursor = HEADER_SIZE
    for i, lump in enumerate(dst_lumps):
        pad = (-cursor) % 4
        out += b"\0" * pad
        cursor += pad
        struct.pack_into("<iiii", out, 12 + i * 16, cursor, len(lump["data"]), lump["ver"], lump["unc"])
        out += lump["data"]
        cursor += len(lump["data"])
    dst.write_bytes(out)
    print(f"写出 {dst.name} {len(out):,} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
