# -*- coding: utf-8 -*-
# R266：把改前 BSP 的 stringtable_dictionary.dct 追加进新编译 BSP 的 PAKFILE。
# 保留新 BSP 自动生成的 cubemap，只补 DCT；不改正式 VMF。
from __future__ import annotations

import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
NEW_BSP = ROOT / "maps" / "campaign" / "maze_c2.bsp"
OLD_BSP = Path(r"D:\L4D2_Work\r266_maze_c2_stair_20261202-042130\maze_c2.bsp")
OUT = ROOT / "reports" / "r266_maze_c2_pak_dct.json"
HEADER = 12
PAK_INDEX = 40


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def read_pak(raw: bytes):
    """读取 BSP PAKFILE 的 offset/length 和 zip。"""
    off, length, ver, four = struct.unpack_from("<iiii", raw, HEADER + PAK_INDEX * 16)
    data = raw[off:off + length]
    return off, length, data, zipfile.ZipFile(io.BytesIO(data))


def main() -> int:
    """执行 DCT 补包并输出审计 JSON。"""
    old_raw = OLD_BSP.read_bytes()
    new_raw = NEW_BSP.read_bytes()
    _, _, old_pak, old_zip = read_pak(old_raw)
    _, _, new_pak, new_zip = read_pak(new_raw)
    if "stringtable_dictionary.dct" not in old_zip.namelist():
        raise RuntimeError("旧 BSP 缺 DCT")
    dct = old_zip.read("stringtable_dictionary.dct")

    # 保留新 cubemap，只追加旧 DCT；全部 STORED，避免 PAK 体积异常。
    items = [(n, new_zip.read(n)) for n in new_zip.namelist()]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for name, data in items:
            z.writestr(name, data)
        z.writestr("stringtable_dictionary.dct", dct)
    pak = buf.getvalue()

    out = bytearray(new_raw)
    out.extend(pak)
    new_off = len(new_raw)
    base = HEADER + PAK_INDEX * 16
    struct.pack_into("<i", out, base + 0, new_off)
    struct.pack_into("<i", out, base + 4, len(pak))
    struct.pack_into("<i", out, base + 8, 0)
    struct.pack_into("<i", out, base + 12, 0)
    final = bytes(out)
    NEW_BSP.write_bytes(final)

    # 补包后重新解析，确认实体/静态道具数量没有变化。
    check = BSP(str(NEW_BSP))
    if len(check.ents.entities) != 638 or len(check.props) != 243:
        raise RuntimeError("最终 BSP 实体/静态道具数量变化")
    _, _, final_pak, final_zip = read_pak(final)
    audit = {
        "round": "R266",
        "map": "maze_c2",
        "old_bsp_bytes": len(old_raw),
        "new_bsp_before_pak_bytes": len(new_raw),
        "final_bsp_bytes": len(final),
        "final_bsp_sha256": sha(final),
        "entities": len(check.ents.entities),
        "static_props": len(check.props),
        "pak": {
            "offset": new_off,
            "bytes": len(pak),
            "entries": final_zip.namelist(),
            "dct_bytes": len(dct),
            "dct_sha256": sha(dct),
            "dct_paths_bsp": dct.count(b"maps/maze_c2.bsp"),
            "dct_paths_nav": dct.count(b"maps/maze_c2.nav"),
            "test_residue": any(x in dct for x in (b"r266", b"_r266", b"test_dct")),
        },
        "old_pak_entries": old_zip.namelist(),
        "new_pak_before_entries": new_zip.namelist(),
    }
    if audit["pak"]["dct_paths_bsp"] < 1 or audit["pak"]["dct_paths_nav"] < 1:
        raise RuntimeError(f"DCT 路径异常: {audit['pak']}")
    if audit["pak"]["test_residue"]:
        raise RuntimeError("DCT 含测试残留")
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
