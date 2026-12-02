# -*- coding: utf-8 -*-
"""R263：把 R261 的 stringtable_dictionary.dct 回填进新编译 BSP 的 PAKFILE。

VBSP 重编译后 PAKFILE 只剩新 cubemap 条目，缺 DCT 会让 console 报
missing stringtable dictionary。本脚本：
- 读取新 BSP 现有 PAKFILE 的全部条目（保留新 cubemap）；
- 从 R261 改前 BSP 的 PAKFILE 取出 DCT；
- 用 ZIP_STORED 重建 PAK，追加到新 BSP 末尾，只改 BSP 头 PAKFILE 的
  offset/length；其它 63 个 lump 原始字节不动。
"""
from __future__ import annotations

import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
OLD_BSP = Path(r"D:\L4D2_Work\r269_maze_alone_low_entry_20261202-073136\maze_alone_pre.bsp")
OUT = ROOT / "reports" / "r269_pak_dct.json"
HEADER = 12
PAK_INDEX = 40
DCT_NAME = "stringtable_dictionary.dct"


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def read_pak(raw: bytes):
    """读取 BSP PAKFILE 的 off/length 和 zip。"""
    off, length, ver, four = struct.unpack_from("<iiii", raw, HEADER + PAK_INDEX * 16)
    data = raw[off:off + length]
    return off, length, data, zipfile.ZipFile(io.BytesIO(data))


def main() -> int:
    """回填 DCT 并输出审计。"""
    old_raw = OLD_BSP.read_bytes()
    new_raw = BSP_PATH.read_bytes()
    _, _, old_pak, old_zip = read_pak(old_raw)
    _, _, new_pak, new_zip = read_pak(new_raw)
    if DCT_NAME not in old_zip.namelist():
        raise RuntimeError("旧 BSP 缺 DCT")
    dct = old_zip.read(DCT_NAME)

    # 幂等：若新 BSP 已含 DCT（上次已成功回填），直接复用现有 PAK，不重复追加。
    if DCT_NAME in new_zip.namelist():
        pak = new_pak
        final = new_raw
    else:
        # 保留新 BSP 的 cubemap 条目，再把 DCT 追加为最后一个条目。
        items = [(n, new_zip.read(n)) for n in new_zip.namelist()]
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
            for name, data in items:
                z.writestr(name, data)
            z.writestr(DCT_NAME, dct)
        pak = buf.getvalue()

        # 只追加 PAK 到文件末尾，并更新头部的 PAKFILE offset/length。
        out = bytearray(new_raw)
        out.extend(pak)
        new_off = len(new_raw)
        base = HEADER + PAK_INDEX * 16
        struct.pack_into("<i", out, base + 0, new_off)
        struct.pack_into("<i", out, base + 4, len(pak))
        struct.pack_into("<i", out, base + 8, 0)
        struct.pack_into("<i", out, base + 12, 0)
        final = bytes(out)
        BSP_PATH.write_bytes(final)

    # 复核：PAK 条目、DCT 路径、实体/道具/brush 数不变。
    check = BSP(BSP_PATH)
    names = check.pakfile.namelist() if check.pakfile else []
    if DCT_NAME not in names:
        raise RuntimeError("DCT 回填失败")
    if len(list(check.ents.entities)) != 424 or len(check.props) != 92:
        raise RuntimeError("实体/静态道具数量变化")
    if len(check.brushes) != 1014:
        raise RuntimeError(f"brush 数变化：{len(check.brushes)}")
    dct_bytes = check.pakfile.read(DCT_NAME)
    if dct_bytes.count(b"maps/maze_alone.bsp") < 1:
        raise RuntimeError("DCT 中的 BSP 路径异常")

    audit = {
        "round": "R269",
        "map": "maze_alone",
        "bsp_before_bytes": len(new_raw),
        "bsp_after_bytes": len(final),
        "bsp_sha256": sha(final),
        "pak_entries": names,
        "pak_bytes": len(pak),
        "dct_bytes": len(dct_bytes),
        "dct_sha256": sha(dct_bytes),
        "dct_paths_bsp": dct_bytes.count(b"maps/maze_alone.bsp"),
        "dct_paths_nav": dct_bytes.count(b"maps/maze_alone.nav"),
        "dct_has_nav_path": b"maps/maze_alone.nav" in dct_bytes,
        "entities": len(list(check.ents.entities)),
        "static_props": len(check.props),
        "brushes": len(check.brushes),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())



