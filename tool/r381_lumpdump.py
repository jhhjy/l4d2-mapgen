# -*- coding: utf-8 -*-
"""R381：打印指定 lump 的头 16 字节与长度，用来确认「LUMP40 是不是内嵌 NAV」。

用法：python tool\\r381_lumpdump.py <bsp> <lump 索引> [字节数]
附：同时打印同名 .nav 文件的头 16 字节，便于对照 magic / area_count。
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path


def main() -> int:
    """读 lump 头并打印十六进制。"""
    if len(sys.argv) < 3:
        print("用法：python tool\\r381_lumpdump.py <bsp> <lump> [nbytes]")
        return 2
    bsp = Path(sys.argv[1])
    idx = int(sys.argv[2])
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    data = bsp.read_bytes()
    off, ln, ver, unc = struct.unpack_from("<iiii", data, 12 + idx * 16)
    head = data[off:off + n]
    print(f"BSP   {bsp.name}  lump{idx}  off={off} len={ln:,} ver={ver} unc={unc}")
    print(f"      头 {head.hex(' ').upper()}")
    print(f"      按四字小端解码 {struct.unpack_from('<IIII', data, off)}")
    # pak lump（PK 头）本身是个 zip：列出条目，确认内嵌 NAV / 材质到底装了什么
    if data[off:off + 4] == b"PK\x03\x04":
        import io
        import zipfile

        try:
            with zipfile.ZipFile(io.BytesIO(data[off:off + ln])) as zf:
                entries = [(i.filename, i.file_size) for i in zf.infolist()]
            print(f"      pak 条目 {len(entries)} 个，前 12 条：")
            for nm, sz in entries[:12]:
                print(f"        {nm}  {sz:,}")
            big = sorted(entries, key=lambda e: -e[1])[:3]
            print(f"      最大三条：{[(n, s) for n, s in big]}")
        except Exception as exc:  # noqa: BLE001 只打印，不中断
            print(f"      pak 解析失败：{exc}")

    nav = bsp.with_suffix(".nav")
    if nav.exists():
        nb = nav.read_bytes()
        print(f"NAV   {nav.name}  {len(nb):,} B")
        print(f"      头 {nb[:n].hex(' ').upper()}")
        print(f"      按四字小端解码 {struct.unpack_from('<IIII', nb, 0)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
