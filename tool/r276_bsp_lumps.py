# -*- coding: utf-8 -*-
"""R276：对比改前/改后 BSP 的 lump 体积，确认光照/HDR/可见性差异来源。

直接读 BSP 头部的 lump 目录（64 项 × 16 字节：offset/length/version/fourCC），
不依赖 srctools 的枚举名差异。实体数另用 srctools 解析。

用法：python tool/r276_bsp_lumps.py <bsp...>
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

from srctools.bsp import BSP

WATCH = {
    "LUMP_ENTITIES": 0,
    "LUMP_PLANES": 1,
    "LUMP_VISIBILITY": 4,
    "LUMP_LIGHTING": 8,
    "LUMP_LEAVES": 10,
    "LUMP_MODELS": 14,
    "LUMP_PAKFILE": 40,
    "LUMP_LIGHTING_HDR": 53,
}


def lumps(path: Path) -> dict[int, tuple[int, int]]:
    """返回 {lump_id: (offset, length)}。"""
    raw = path.read_bytes()[: 8 + 64 * 16]
    ver = struct.unpack_from("<i", raw, 0)[0]
    out = {}
    for i in range(64):
        off, length, _ver, _four = struct.unpack_from("<iiii", raw, 8 + i * 16)
        out[i] = (off, length)
    out[-1] = (ver, 0)
    return out


def main() -> int:
    """逐个 BSP 打印关注 lump 的字节数。"""
    for arg in sys.argv[1:]:
        p = Path(arg)
        info = lumps(p)
        print(f"== {p}  {p.stat().st_size} B  header_ver={info[-1][0]}")
        for name, lid in WATCH.items():
            off, length = info[lid]
            print(f"   {name:20s} off={off:>10} len={length:>10}")
        try:
            ents = len(list(BSP(p).ents.entities))
            print("   entities", ents)
        except Exception as exc:  # noqa: BLE001
            print("   entities ERR", exc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
