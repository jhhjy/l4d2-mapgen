# -*- coding: utf-8 -*-
"""R256：把正式 maze_c3.bsp 的 stringtable_dictionary.dct 追加到临时探针 BSP。

探针地图只是测试载体：正式几何不变，但游戏仍需要 DCT，否则可能地图加载失败。
只改 PAKFILE lump 的 off/length 与追加区，不触碰正式 BSP。
"""
from __future__ import annotations

import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FORMAL = ROOT / "maps" / "maze_c3.bsp"
PROBE = ROOT / "maps" / "_r256_bot_probe.bsp"
OUT = ROOT / "reports" / "r256_probe_pak.json"
HEADER = 12
PAK_INDEX = 40
DCT_NAME = "stringtable_dictionary.dct"


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def read_pak(raw: bytes):
    """读取 BSP 的 PAKFILE 头与数据。"""
    off, length, ver, four = struct.unpack_from("<iiii", raw, HEADER + PAK_INDEX * 16)
    return off, length, ver, four, raw[off:off + length]


def main() -> int:
    """保留探针 cubemap，再追加正式 DCT，并回写 PAKFILE 指针。"""
    formal = FORMAL.read_bytes()
    probe = PROBE.read_bytes()
    off, length, ver, four, pak = read_pak(formal)
    z = zipfile.ZipFile(io.BytesIO(pak))
    if DCT_NAME not in z.namelist():
        raise RuntimeError("正式 BSP 缺 DCT")
    dct = z.read(DCT_NAME)

    _, _, _, _, probe_pak = read_pak(probe)
    pz = zipfile.ZipFile(io.BytesIO(probe_pak))
    # 保留探针编译产生的 cubemap；如果编译已带 DCT，先剔除再写正式 DCT。
    items = [(n, pz.read(n)) for n in pz.namelist() if n != DCT_NAME]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as outz:
        for name, data in items:
            outz.writestr(name, data)
        outz.writestr(DCT_NAME, dct)
    newpak = buf.getvalue()

    final = bytearray(probe)
    new_off = len(probe)
    final.extend(newpak)
    base = HEADER + PAK_INDEX * 16
    struct.pack_into("<i", final, base + 0, new_off)
    struct.pack_into("<i", final, base + 4, len(newpak))
    struct.pack_into("<i", final, base + 8, 0)
    struct.pack_into("<i", final, base + 12, 0)
    PROBE.write_bytes(final)

    _, _, _, _, final_pak = read_pak(final)
    fz = zipfile.ZipFile(io.BytesIO(final_pak))
    audit = {
        "formal_bsp_bytes": len(formal),
        "probe_before_bytes": len(probe),
        "probe_final_bytes": len(final),
        "probe_sha256": sha(final),
        "dct_bytes": len(dct),
        "dct_sha256": sha(dct),
        "dct_paths_bsp": dct.count(b"maps/maze_c3.bsp"),
        "dct_paths_nav": dct.count(b"maps/maze_c3.nav"),
        "entries": fz.namelist(),
        "formal_pak_header": [off, length, ver, four],
    }
    if audit["dct_paths_bsp"] < 1 or audit["dct_paths_nav"] < 1:
        raise RuntimeError(f"DCT 路径异常：{audit}")
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
