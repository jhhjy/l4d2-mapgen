# -*- coding: utf-8 -*-
"""R264：从 R260 备份 BSP 复制同机位对照探针（不替换正式图）。"""
from __future__ import annotations

import hashlib
import io
import json
import shutil
import struct
import zipfile
from pathlib import Path

from srctools import Entity
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC_BSP = Path(r"D:\L4D2_Work\r264_skyscraper_c2_light_20261202-003751\skyscraper_c2_pre.bsp")
OUT_BSP = ROOT / "maps" / "_r264_door_before.bsp"
OUT_JSON = ROOT / "reports" / "r264_door_before_probe_bsp.json"
SCRIPT_NAME = "r264_door_cam"
HEADER = 12
PAK_INDEX = 40
DCT_NAME = "stringtable_dictionary.dct"


def sha(path: Path) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def pak_info(raw: bytes):
    """读 PAK 条目。"""
    off, length, ver, four = struct.unpack_from("<iiii", raw, HEADER + PAK_INDEX * 16)
    pak = raw[off:off + length]
    names = []
    dct = 0
    try:
        z = zipfile.ZipFile(io.BytesIO(pak))
        names = z.namelist()
        if DCT_NAME in names:
            dct = len(z.read(DCT_NAME))
    except Exception:
        pass
    return off, length, ver, four, names, dct


def main() -> int:
    """复制 R260 BSP 并注入同一个相机脚本。"""
    src_hash = sha(SRC_BSP)
    if OUT_BSP.exists():
        OUT_BSP.unlink()
    shutil.copy2(SRC_BSP, OUT_BSP)
    before = pak_info(OUT_BSP.read_bytes())

    bsp = BSP(OUT_BSP)
    ents_before = list(bsp.ents.entities)
    if any(e.get("vscripts") == SCRIPT_NAME for e in ents_before):
        raise RuntimeError("R260 备份已有同名脚本")
    bsp.ents.add_ent(Entity(bsp.ents, keys={
        "classname": "logic_script",
        "origin": "-2895 -280 380",
        "vscripts": SCRIPT_NAME,
        "spawnflags": "0",
    }))
    bsp.save()
    check = BSP(OUT_BSP)
    ents_after = list(check.ents.entities)
    if len(ents_after) != len(ents_before) + 1:
        raise RuntimeError(f"实体数异常 {len(ents_before)}->{len(ents_after)}")
    if sha(SRC_BSP) != src_hash:
        raise RuntimeError("R260 备份被意外修改")
    after = pak_info(OUT_BSP.read_bytes())
    if DCT_NAME not in after[4]:
        raise RuntimeError("对照探针丢 DCT")
    result = {
        "round": "R264-before",
        "src": "R260 formal backup",
        "src_bsp_bytes": SRC_BSP.stat().st_size,
        "src_bsp_sha256": src_hash,
        "probe_bsp_bytes": OUT_BSP.stat().st_size,
        "probe_bsp_sha256": sha(OUT_BSP),
        "entities_before": len(ents_before),
        "entities_after": len(ents_after),
        "script_name": SCRIPT_NAME,
        "src_pak": {"entries": before[4], "dct_bytes": before[5]},
        "probe_pak": {"entries": after[4], "dct_bytes": after[5]},
    }
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
