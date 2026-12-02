# -*- coding: utf-8 -*-
"""R255：把正式 maze_c2.bsp 的 stringtable_dictionary.dct 追加到临时探针 BSP。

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
FORMAL = ROOT / "maps" / "maze_c2.bsp"
PROBE = ROOT / "maps" / "_r255_bot_probe.bsp"
OUT = ROOT / "reports" / "r255_probe_pak.json"
HEADER = 12
PAK_INDEX = 40


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def read_pak(raw: bytes):
    off, length, ver, four = struct.unpack_from("<iiii", raw, HEADER + PAK_INDEX * 16)
    return off, length, ver, four, raw[off:off + length]


def main() -> int:
    formal = FORMAL.read_bytes()
    probe = PROBE.read_bytes()
    off, length, ver, four, pak = read_pak(formal)
    z = zipfile.ZipFile(io.BytesIO(pak))
    if "stringtable_dictionary.dct" not in z.namelist():
        raise RuntimeError("正式 BSP 缺 DCT")
    dct = z.read("stringtable_dictionary.dct")

    _, _, _, _, probe_pak = read_pak(probe)
    pz = zipfile.ZipFile(io.BytesIO(probe_pak))
    # 保留探针编译产生的 cubemap；追加正式 DCT，全部 STORED。
    items = [(n, pz.read(n)) for n in pz.namelist()]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as outz:
        for name, data in items:
            outz.writestr(name, data)
        outz.writestr("stringtable_dictionary.dct", dct)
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
        "dct_paths_bsp": dct.count(b"maps/maze_c2.bsp"),
        "dct_paths_nav": dct.count(b"maps/maze_c2.nav"),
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
