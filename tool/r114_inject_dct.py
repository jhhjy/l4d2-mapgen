# -*- coding: utf-8 -*-
"""R114：把旧 metro_c3 的原生 stringtable 词典注入重烘焙后的 BSP。

只改 PAKFILE 条目，几何/光照/实体 lump 保持逐字节不变。
"""
from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SOURCE_DCT_BSP = ROOT / "maps" / "r114_metro_c3_light_rhythm_20261128-122938" / "game_metro_c3.bsp"
TARGET_BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
OUT_BSP = ROOT / "maps" / "campaign" / "_r114_ambient_dct.bsp"
OUT_DCT = ROOT / "maps" / "r114_metro_c3_stringtable.dct"
AUDIT = ROOT / "reports" / "r114_dct_inject_audit.json"
DCT_NAME = "stringtable_dictionary.dct"


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def lumps_snapshot(bsp: BSP) -> dict[str, tuple[int, str]]:
    """记录所有 BSP lump 的大小和哈希。"""
    result = {}
    for name in dir(BSP_LUMPS):
        if not name.isupper():
            continue
        try:
            data = bytes(bsp.lumps[getattr(BSP_LUMPS, name)].data)
        except Exception:
            continue
        result[name] = (len(data), sha(data))
    return result


def read_dct(path: Path) -> bytes:
    """从 BSP PAKFILE 读取词典。"""
    bsp = BSP(str(path))
    pak = bytes(bsp.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(pak)) as z:
        return z.read(DCT_NAME)


def main() -> int:
    """执行注入并输出审计。"""
    if not SOURCE_DCT_BSP.exists() or not TARGET_BSP.exists():
        raise SystemExit("缺少词典源 BSP 或目标 BSP")
    dct = read_dct(SOURCE_DCT_BSP)
    if len(dct) != 1491913:
        raise RuntimeError(f"词典尺寸异常: {len(dct)}")
    if b"maps/metro_c3.bsp" not in dct:
        raise RuntimeError("词典未包含 metro_c3.bsp 路径")
    OUT_DCT.write_bytes(dct)

    target = BSP(str(TARGET_BSP))
    before = lumps_snapshot(target)
    old_pak = bytes(target.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(old_pak)) as z:
        names = z.namelist()
        payloads = {name: z.read(name) for name in names}

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zout:
        for name in names:
            if name == DCT_NAME:
                continue
            zout.writestr(name, payloads[name], compress_type=zipfile.ZIP_STORED)
        zout.writestr(DCT_NAME, dct, compress_type=zipfile.ZIP_STORED)

    target.lumps[BSP_LUMPS.PAKFILE].data = buf.getvalue()
    target.save(str(OUT_BSP))
    after_bsp = BSP(str(OUT_BSP))
    after = lumps_snapshot(after_bsp)
    non_pak_diffs = [name for name in before if name != "PAKFILE" and before[name] != after.get(name)]

    with zipfile.ZipFile(io.BytesIO(bytes(after_bsp.lumps[BSP_LUMPS.PAKFILE].data))) as z:
        entries = sorted(z.namelist())
        injected = z.read(DCT_NAME)
    if sha(injected) != sha(dct):
        raise RuntimeError("注入后的 dct 哈希不一致")
    if non_pak_diffs:
        raise RuntimeError(f"非 PAKFILE lump 被改动: {non_pak_diffs}")

    result = {
        "round": "R114",
        "map": "metro_c3",
        "change": "ambient light_environment warmed and dimmed, BSP rebuilt, dictionary preserved",
        "source_dct_bsp": str(SOURCE_DCT_BSP),
        "target_bsp": str(TARGET_BSP),
        "out_bsp": str(OUT_BSP),
        "dct_path": str(OUT_DCT),
        "dct_bytes": len(dct),
        "dct_sha256": sha(dct),
        "bsp": {
            "old_bytes": TARGET_BSP.stat().st_size,
            "new_bytes": OUT_BSP.stat().st_size,
            "old_sha256": sha(TARGET_BSP.read_bytes()),
            "new_sha256": sha(OUT_BSP.read_bytes()),
            "pak_entries_before": names,
            "pak_entries_after": entries,
            "non_pakfile_lump_diffs": non_pak_diffs,
        },
        "all_non_pak_lumps_identical": not non_pak_diffs,
    }
    AUDIT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
