# -*- coding: utf-8 -*-
"""R276：对比新旧 BSP 内嵌 PAK 的条目，定位 5MB 体积变化来源。

用法：python tool/r276_pak_list.py <bsp...>
"""
from __future__ import annotations

import io
import struct
import sys
import zipfile
from pathlib import Path


def pak_bytes(path: Path) -> bytes:
    """按 BSP 头读出 PAKFILE lump 的原始字节。"""
    raw = path.read_bytes()
    off, length, _v, _f = struct.unpack_from("<iiii", raw, 8 + 40 * 16)
    return raw[off:off + length]


def main() -> int:
    """打印每个 PAK 的条目数与最大的 10 个条目。"""
    for arg in sys.argv[1:]:
        p = Path(arg)
        pak = pak_bytes(p)
        print(f"== {p}  pak_bytes={len(pak)}")
        try:
            z = zipfile.ZipFile(io.BytesIO(pak))
        except Exception as exc:  # noqa: BLE001
            print("   ZIP_ERR", exc)
            continue
        infos = sorted(z.infolist(), key=lambda i: -i.file_size)
        print("   entries", len(infos))
        for i in infos[:10]:
            print(f"   {i.file_size:>10} -> {i.compress_size:>10}  {i.filename}")
        sizes = {}
        for i in infos:
            key = i.filename.split("/")[0]
            sizes[key] = sizes.get(key, 0) + i.file_size
        print("   by_top_dir", sorted(sizes.items(), key=lambda kv: -kv[1])[:8])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
