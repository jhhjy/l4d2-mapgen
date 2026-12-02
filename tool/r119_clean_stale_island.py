# -*- coding: utf-8 -*-
"""R119b：清掉 island_c1/c2 BSP PAKFILE 里的 bspzip stale.txt 标记。

console 的 `This map is not final` 原文明确要求
`rebuilt without -keepstalezip`；stale.txt 就是该标记。删除它不会碰
几何/光照/实体，也不会删 dct；仍然只改 PAKFILE，其它 lump 原始字节不变。
"""
from __future__ import annotations

import hashlib
import io
import json
import shutil
import struct
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "r119_island_dct_cleanup_20261128-144850"
DCT_NAME = "stringtable_dictionary.dct"
STALE_NAME = "stale.txt"
HEADER_SIZE = 8 + 64 * 16
REVISION_OFFSET = HEADER_SIZE
AUDIT = ROOT / "reports" / "r119_island_dct_cleanup_audit.json"

MAPS = [
    {
        "name": "island_c1",
        "old_sha": "CBCCE96C6AB553E754BDBE5122444A96ADBD8A9C8EC26A2A12E60E846597581C",
    },
    {
        "name": "island_c2",
        "old_sha": "BC3C8A548728BDA14B9515B64C94BA8D9EFB6A7026546A89FAB79BEE83F7BC6E",
    },
]


def sha_bytes(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def sha_path(path: Path) -> str:
    """返回文件 SHA256。"""
    return sha_bytes(path.read_bytes())


def read_header(data: bytes) -> tuple[int, list[tuple[int, int, int, int]], bytes]:
    """读取 L4D2 BSP 头；字段顺序 version, offset, length, uncomp。"""
    if data[:4] != b"VBSP":
        raise RuntimeError("不是 VBSP")
    version = struct.unpack_from("<i", data, 4)[0]
    entries = [struct.unpack_from("<iiii", data, 8 + i * 16) for i in range(64)]
    revision = data[REVISION_OFFSET:REVISION_OFFSET + 4]
    return version, entries, revision


def read_blobs(path: Path) -> tuple[bytes, list[bytes], bytes]:
    """读取 64 个 lump 原始字节，不触发 srctools 解析。"""
    data = path.read_bytes()
    _version, entries, revision = read_header(data)
    return data, [data[o:o + n] for _v, o, n, _u in entries], revision


def align4(value: int) -> int:
    """4 字节对齐。"""
    return value + (-value % 4)


def patch_lump(old_path: Path, new_blob: bytes, out_path: Path) -> tuple:
    """只替换 PAKFILE，重建 BSP 头；其它 lump 原始字节逐段保留。"""
    old_data, blobs, revision = read_blobs(old_path)
    version, entries, _revision = read_header(old_data)
    blobs[BSP_LUMPS.PAKFILE.value] = new_blob

    offset = HEADER_SIZE + 4
    new_entries = []
    for idx, (old_entry, blob) in enumerate(zip(entries, blobs)):
        lump_ver, _old_off, _old_len, uncomp = old_entry
        if offset % 4:
            offset += 4 - (offset % 4)
        new_entries.append(
            (lump_ver, offset, len(blob), 0 if idx == BSP_LUMPS.PAKFILE.value else uncomp)
        )
        offset += len(blob)

    out = bytearray(b"VBSP" + struct.pack("<i", version))
    for lump_ver, off, length, uncomp in new_entries:
        out += struct.pack("<iiii", lump_ver, off, length, uncomp)
    out += b"\0" * (HEADER_SIZE - len(out))
    out += revision
    for idx, (_ver, off, _length, _uncomp) in enumerate(new_entries):
        if len(out) < off:
            out += b"\0" * (off - len(out))
        out += blobs[idx]
    out_path.write_bytes(bytes(out))
    return version, entries, new_entries


def main() -> int:
    """清理两张图的 stale 标记并写审计。"""
    if not BACKUP.exists():
        raise SystemExit(f"缺少 R119 cleanup 备份: {BACKUP}")
    results = []
    for item in MAPS:
        name = item["name"]
        target = ROOT / "maps" / "campaign" / f"{name}.bsp"
        out = ROOT / "maps" / "campaign" / f"_r119_{name}_clean.bsp"
        if not target.exists():
            raise SystemExit(f"缺少 {target}")
        if sha_path(target) != item["old_sha"]:
            raise SystemExit(f"{name} 当前 BSP 不是 R119 DCT 版本，停止")
        if not (BACKUP / f"{name}.bsp").exists():
            raise SystemExit(f"备份缺少 {name}.bsp")

        old_raw, old_blobs, old_rev = read_blobs(target)
        bsp = BSP(str(target))
        old_pak = bytes(bsp.lumps[BSP_LUMPS.PAKFILE].data)
        with zipfile.ZipFile(io.BytesIO(old_pak)) as z:
            old_names = z.namelist()
            payloads = {n: z.read(n) for n in old_names}
        if STALE_NAME not in old_names:
            raise RuntimeError(f"{name} PAKFILE 没有 stale.txt，状态异常")
        if DCT_NAME not in old_names:
            raise RuntimeError(f"{name} PAKFILE 没有 dct，状态异常")

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zout:
            for n in old_names:
                if n in (STALE_NAME, DCT_NAME):
                    continue
                zout.writestr(n, payloads[n], compress_type=zipfile.ZIP_STORED)
            zout.writestr(DCT_NAME, payloads[DCT_NAME], compress_type=zipfile.ZIP_STORED)

        with zipfile.ZipFile(io.BytesIO(buf.getvalue())) as z:
            new_names = z.namelist()
            got_dct = z.read(DCT_NAME)
        if STALE_NAME in new_names or got_dct != payloads[DCT_NAME]:
            raise RuntimeError(f"{name} PAKFILE 清理结果异常")

        _v, _old_entries, _new_entries = patch_lump(target, buf.getvalue(), out)
        after_raw, after_blobs, after_rev = read_blobs(out)
        non_pak = [
            i for i in range(64)
            if i != BSP_LUMPS.PAKFILE.value and old_blobs[i] != after_blobs[i]
        ]
        if non_pak:
            raise RuntimeError(f"{name} 非 PAKFILE lump 被改动: {non_pak}")
        if after_rev != old_rev:
            raise RuntimeError(f"{name} map revision 被改动")

        loaded = BSP(str(out))
        with zipfile.ZipFile(io.BytesIO(bytes(loaded.lumps[BSP_LUMPS.PAKFILE].data))) as z:
            entries = z.namelist()
            dct2 = z.read(DCT_NAME)
        if entries != new_names or dct2 != got_dct:
            raise RuntimeError(f"{name} 输出 PAKFILE 校验失败")

        shutil.copy2(out, target)
        results.append({
            "map": name,
            "target_bsp": str(target),
            "out_bsp": str(out),
            "bsp": {
                "old_bytes": len(old_raw),
                "new_bytes": out.stat().st_size,
                "old_sha256": sha_bytes(old_raw),
                "new_sha256": sha_path(target),
                "pak_entries_before": old_names,
                "pak_entries_after": entries,
                "non_pakfile_lump_diffs": non_pak,
                "map_revision_preserved": after_rev == old_rev,
            },
            "stale_removed": True,
            "dct_bytes": len(got_dct),
            "dct_sha256": sha_bytes(got_dct),
        })

    audit = {
        "round": "R119b",
        "maps": [r["map"] for r in results],
        "change": "remove bspzip stale.txt marker from c1/c2 PAKFILE; preserve dct and every non-PAKFILE lump",
        "backup": str(BACKUP),
        "results": results,
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
