# -*- coding: utf-8 -*-
"""R121：给 skyscraper_c1/c2/c3 装入引擎自动保存的 DCT。

- skyscraper_c2：自动 BSP 只差 PAKFILE，直接采用。
- skyscraper_c1/skyscraper_c2：自动 BSP 还改了 GAME_LUMP，不能整包用；只抽 DCT，
  追加到原 BSP 的 PAKFILE 末尾（两张原 BSP 的 PAKFILE 都在文件末尾），
  其它 63 个 lump 和 GAME_LUMP 完全不动。
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import struct
import sys
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from r119_inject_island_dct import read_blobs, sha_bytes, sha_path  # noqa: E402

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "r123_skyscraper_dct_backup_20261128-153829"
AUDIT = ROOT / "reports" / "r123_skyscraper_dct_inject_audit.json"

ITEMS = [
    {
        "map": "skyscraper_c1",
        "base": BACKUP / "skyscraper_c1.bsp",
        "target": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
        "auto": GAME / "maps" / "skyscraper_c1.bsp",
    },
    {
        "map": "skyscraper_c2",
        "base": BACKUP / "skyscraper_c2.bsp",
        "target": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
        "auto": GAME / "maps" / "skyscraper_c2.bsp",
    },
    {
        "map": "skyscraper_c3",
        "base": BACKUP / "skyscraper_c3.bsp",
        "target": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
        "auto": GAME / "maps" / "skyscraper_c3.bsp",
    },
]


def pak_entry(raw: bytes) -> tuple[int, int, bytes]:
    """取 PAKFILE（索引 40）的 offset/length/bytes。"""
    es = [struct.unpack_from("<iiii", raw, 8 + i * 16) for i in range(64)]
    off, length = es[40][1], es[40][2]
    return off, length, raw[off:off + length]


def append_dct(raw: bytes, dct: bytes) -> bytes:
    """把新 PAKFILE 追加到文件末尾并改头部指向，旧 PAK 字节保留作死区。

    这样无论原 PAKFILE 是否在文件末尾，都不会移动任何旧 lump，
    GAME_LUMP 内部绝对 file_off 保持不变。
    """
    off, length, pak = pak_entry(raw)
    old = zipfile.ZipFile(io.BytesIO(pak))
    items = [(n, old.read(n)) for n in old.namelist()]
    new_io = io.BytesIO()
    with zipfile.ZipFile(new_io, "w", zipfile.ZIP_STORED) as z:
        for n, data in items:
            z.writestr(n, data)
        z.writestr("stringtable_dictionary.dct", dct)
    new_pak = new_io.getvalue()
    out = bytearray(raw)
    out.extend(new_pak)
    new_off = len(raw)
    struct.pack_into("<i", out, 8 + 40 * 16 + 4, new_off)
    struct.pack_into("<i", out, 8 + 40 * 16 + 8, len(new_pak))
    struct.pack_into("<i", out, 8 + 40 * 16 + 12, 0)
    return bytes(out)


def dct_info(raw: bytes, map_name: str, dct: bytes) -> dict:
    """校验 DCT 路径与残留。"""
    return {
        "bytes": len(dct),
        "sha256": sha_bytes(dct),
        "bsp_paths": len(re.findall((r"maps/" + map_name + r"\.bsp").encode(), dct)),
        "nav_paths": len(re.findall((r"maps/" + map_name + r"\.nav").encode(), dct)),
        "test_residue": bool(re.search(rb"r120|r121|_r121|test_dct", dct)),
        "pak_entries": [n for n in zipfile.ZipFile(io.BytesIO(pak_entry(raw)[2])).namelist()],
    }


def main() -> int:
    """逐图生成并审计。"""
    results = []
    for item in ITEMS:
        map_name = item["map"]
        base = Path(item["base"])
        target = Path(item["target"])
        auto = Path(item["auto"])
        if not base.exists() or not auto.exists():
            raise SystemExit(f"{map_name} 缺少 base/auto")
        raw, blobs, rev = read_blobs(base)
        araw, ablobs, arev = read_blobs(auto)
        _, _, apak = pak_entry(araw)
        with zipfile.ZipFile(io.BytesIO(apak)) as z:
            if "stringtable_dictionary.dct" not in z.namelist():
                raise SystemExit(f"{map_name} 自动 BSP 没有 DCT")
            dct = z.read("stringtable_dictionary.dct")

        # 三张图自动 BSP 都改了 GAME_LUMP/几何；只抽 DCT 追加到原 BSP，
        # 原 lump 全部保持不动，避免 GAME_LUMP 内部绝对 file_off 失效。
        auto_extra = [i for i in range(64) if i != BSP_LUMPS.PAKFILE.value and ablobs[i] != blobs[i]]
        final = append_dct(raw, dct)

        out_raw, out_blobs, out_rev = read_blobs_bytes(final)
        diffs = [i for i in range(64) if out_blobs[i] != blobs[i]]
        if diffs not in ([BSP_LUMPS.PAKFILE.value], []):
            raise RuntimeError(f"{map_name} 非 PAKFILE lump 被改动: {diffs}")
        if out_blobs[BSP_LUMPS.GAME_LUMP.value] != blobs[BSP_LUMPS.GAME_LUMP.value]:
            raise RuntimeError(f"{map_name} GAME_LUMP 被改动")
        if out_rev != rev:
            raise RuntimeError(f"{map_name} map revision 被改动")

        # 静态道具与 PAKFILE 健康检查
        tmp = ROOT / "maps" / "campaign" / f"_r123_{map_name}.bsp"
        tmp.write_bytes(final)
        bsp = BSP(str(tmp))
        if len(bsp.props) == 0:
            raise RuntimeError(f"{map_name} props 解析为空")
        info = dct_info(final, map_name, dct)
        if info["bsp_paths"] != 2 or info["nav_paths"] != 1 or info["test_residue"]:
            raise RuntimeError(f"{map_name} DCT 路径异常: {info}")
        if "stringtable_dictionary.dct" not in info["pak_entries"]:
            raise RuntimeError(f"{map_name} 最终 PAKFILE 缺 DCT")
        tmp.unlink()

        target.write_bytes(final)
        shutil.copy2(target, GAME / "maps" / f"{map_name}.bsp")
        results.append({
            "map": map_name,
            "base_bytes": len(raw),
            "auto_bytes": len(araw),
            "final_bytes": len(final),
            "auto_extra_lumps": auto_extra,
            "changed_lumps": diffs,
            "map_revision_preserved": out_rev == rev,
            "dct": info,
            "props": len(bsp.props),
            "bsp_sha256": sha_bytes(final),
        })

    audit = {
        "round": "R123",
        "maps": [r["map"] for r in results],
        "change": "skyscraper_c1/c2/c3 自动 BSP 均改了 GAME_LUMP/几何，只抽 DCT 追加到原 BSP 的 PAKFILE",
        "backup": str(BACKUP),
        "results": results,
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


def read_blobs_bytes(raw: bytes):
    """从内存 BSP 取 64 个 lump 和 revision。"""
    es = [struct.unpack_from("<iiii", raw, 8 + i * 16) for i in range(64)]
    return raw, {i: raw[e[1]:e[1] + e[2]] for i, e in enumerate(es)}, raw[8 + 64 * 16:8 + 64 * 16 + 4]


if __name__ == "__main__":
    raise SystemExit(main())


