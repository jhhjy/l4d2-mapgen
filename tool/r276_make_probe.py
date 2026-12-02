# -*- coding: utf-8 -*-
"""R275：从正式 maze_alone.bsp 生成低区入口 BOT/NAV 探针。

只复制正式 BSP，向 ENTITIES lump 追加一个不参与碰撞的 logic_script；
同时复制正式 NAV 并把 header 改成探针 BSP 长度。正式 VMF/BSP/NAV 一字节不动。
"""
from __future__ import annotations

import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path
import shutil

from srctools import Entity
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC_BSP = ROOT / "maps" / "maze_alone.bsp"
SRC_NAV = ROOT / "maps" / "maze_alone.nav"
PROBE = "_r275_bot_probe"
OUT_BSP = ROOT / "maps" / f"{PROBE}.bsp"
OUT_NAV = ROOT / "maps" / f"{PROBE}.nav"
OUT_JSON = ROOT / "reports" / "R276_bot_probe_bsp.json"
SCRIPT_NAME = "r275_bot_probe"
PAK_INDEX = 40
DCT_NAME = "stringtable_dictionary.dct"


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def pak_info(raw: bytes):
    """读取 BSP 内部 PAK 偏移、长度、版本与条目。"""
    off, length, ver, four = struct.unpack_from("<iiii", raw, 12 + PAK_INDEX * 16)
    pak = raw[off:off + length]
    names = []
    dct_bytes = 0
    try:
        z = zipfile.ZipFile(io.BytesIO(pak))
        names = z.namelist()
        if DCT_NAME in names:
            dct_bytes = len(z.read(DCT_NAME))
    except Exception:
        pass
    return off, length, ver, four, names, dct_bytes


def main() -> int:
    """复制 BSP/NAV 并注入只读探针脚本实体。"""
    if not SRC_BSP.exists() or not SRC_NAV.exists():
        raise RuntimeError("正式 maze_alone BSP/NAV 缺失")
    src_hash = sha(SRC_BSP)
    src_nav_hash = sha(SRC_NAV)

    OUT_BSP.unlink(missing_ok=True)
    OUT_NAV.unlink(missing_ok=True)
    shutil.copy2(SRC_BSP, OUT_BSP)
    before = pak_info(OUT_BSP.read_bytes())

    bsp = BSP(OUT_BSP)
    ents_before = list(bsp.ents.entities)
    if any(e.get("vscripts") == SCRIPT_NAME for e in ents_before):
        raise RuntimeError("正式 BSP 已有同名探针脚本，拒绝重复注入")

    # 脚本实体无碰撞；原点只用于日志辨认。
    probe_ent = Entity(bsp.ents, keys={
        "classname": "logic_script",
        "origin": "2142 1925 193",
        "vscripts": SCRIPT_NAME,
        "spawnflags": "0",
    })
    bsp.ents.add_ent(probe_ent)
    bsp.save()

    check = BSP(OUT_BSP)
    ents_after = list(check.ents.entities)
    scripts = [e.get("vscripts") for e in ents_after if e["classname"] == "logic_script"]
    if SCRIPT_NAME not in scripts:
        raise RuntimeError(f"脚本实体注入失败：{scripts}")
    if len(ents_after) != len(ents_before) + 1:
        raise RuntimeError(f"实体数量异常：{len(ents_before)} -> {len(ents_after)}")
    if sha(SRC_BSP) != src_hash:
        raise RuntimeError("正式 BSP 被意外修改")

    after = pak_info(OUT_BSP.read_bytes())
    if DCT_NAME not in after[4]:
        raise RuntimeError(f"探针 BSP 丢失 DCT：{after[4]}")

    # 正式 NAV 只改 header 的 BSP 长度，不执行 nav_generate。
    nav = bytearray(SRC_NAV.read_bytes())
    struct.pack_into("<I", nav, 12, OUT_BSP.stat().st_size)
    OUT_NAV.write_bytes(nav)
    if struct.unpack_from("<I", OUT_NAV.read_bytes(), 12)[0] != OUT_BSP.stat().st_size:
        raise RuntimeError("探针 NAV header 未对齐")

    result = {
        "round": "R276",
        "map": "maze_alone",
        "src_bsp_bytes": SRC_BSP.stat().st_size,
        "src_bsp_sha256": src_hash,
        "src_nav_bytes": SRC_NAV.stat().st_size,
        "src_nav_sha256": src_nav_hash,
        "probe_bsp_bytes": OUT_BSP.stat().st_size,
        "probe_bsp_sha256": sha(OUT_BSP),
        "probe_nav_bytes": OUT_NAV.stat().st_size,
        "probe_nav_sha256": sha(OUT_NAV),
        "entities_before": len(ents_before),
        "entities_after": len(ents_after),
        "logic_scripts": scripts,
        "src_pak": {"off": before[0], "length": before[1], "version": before[2],
                    "four": before[3], "entries": before[4], "dct_bytes": before[5]},
        "probe_pak": {"off": after[0], "length": after[1], "version": after[2],
                      "four": after[3], "entries": after[4], "dct_bytes": after[5]},
        "script_name": SCRIPT_NAME,
    }
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
