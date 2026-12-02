# -*- coding: utf-8 -*-
"""R280B：生成 maze_alone 高度剖面探针 BSP + NAV（只读诊断，不改正式地图）。

复用 R280 的做法：复制正式 BSP 追加一个 logic_script；复制正式 NAV 只改头
bsp_size。正式 VMF/BSP/NAV 全程只读。
"""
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
SRC_BSP = ROOT / "maps" / "maze_alone.bsp"
SRC_NAV = ROOT / "maps" / "maze_alone.nav"
PROBE = ROOT / "maps" / "_R280b_maze_profile"
PROBE_BSP = PROBE.with_suffix(".bsp")
PROBE_NAV = PROBE.with_suffix(".nav")
OUT = ROOT / "reports" / "r280b_probe.json"
SCRIPT_NAME = "r280b_navprobe"
PAK_INDEX = 40
DCT_NAME = "stringtable_dictionary.dct"


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def pak_info(raw: bytes):
    """读取 BSP 内部 PAK 的 off/length 与 zip 条目。"""
    off, length, ver, four = struct.unpack_from("<iiii", raw, 12 + PAK_INDEX * 16)
    names = []
    dct_bytes = 0
    try:
        z = zipfile.ZipFile(io.BytesIO(raw[off:off + length]))
        names = z.namelist()
        if DCT_NAME in names:
            dct_bytes = len(z.read(DCT_NAME))
    except Exception:
        pass
    return {"off": off, "length": length, "version": ver, "four": four,
            "entries": names, "dct_bytes": dct_bytes}


def main() -> int:
    """生成探针 BSP/NAV 并输出字节级审计。"""
    src_hash = sha(SRC_BSP.read_bytes())
    if PROBE_BSP.exists():
        PROBE_BSP.unlink()
    if PROBE_NAV.exists():
        PROBE_NAV.unlink()

    shutil.copy2(SRC_BSP, PROBE_BSP)
    pak_before = pak_info(PROBE_BSP.read_bytes())

    bsp = BSP(PROBE_BSP)
    ents_before = len(bsp.ents.entities)
    bsp.ents.add_ent(Entity(bsp.ents, keys={
        "classname": "logic_script",
        "origin": "2260 1600 0",
        "vscripts": SCRIPT_NAME,
        "spawnflags": "0",
    }))
    bsp.save()

    check = BSP(PROBE_BSP)
    ents_after = len(check.ents.entities)
    scripts = [e.get("vscripts") for e in check.ents.entities if e["classname"] == "logic_script"]
    if SCRIPT_NAME not in scripts:
        raise RuntimeError(f"脚本注入失败：{scripts}")
    if ents_after != ents_before + 1:
        raise RuntimeError(f"实体数量异常：{ents_before} -> {ents_after}")
    if sha(SRC_BSP.read_bytes()) != src_hash:
        raise RuntimeError("正式 BSP 被意外修改")

    pak_after = pak_info(PROBE_BSP.read_bytes())
    if DCT_NAME not in pak_after["entries"]:
        raise RuntimeError("探针 BSP 丢失 DCT")

    # 探针 NAV：只改 v16 头 offset 12 的 bsp_size。
    nav_src = SRC_NAV.read_bytes()
    nav_after = bytearray(nav_src)
    old_size = struct.unpack_from("<I", nav_src, 12)[0]
    struct.pack_into("<I", nav_after, 12, PROBE_BSP.stat().st_size)
    changed = [i for i in range(len(nav_src)) if nav_src[i] != nav_after[i]]
    if any(i < 12 or i > 15 for i in changed):
        raise RuntimeError(f"NAV 头出现非头部字节变化：{changed}")
    PROBE_NAV.write_bytes(nav_after)

    result = {
        "round": "R280B",
        "map": "maze_alone",
        "src_bsp_bytes": SRC_BSP.stat().st_size,
        "src_bsp_sha256": src_hash,
        "src_nav_bytes": len(nav_src),
        "src_nav_sha256": sha(nav_src),
        "probe_bsp_bytes": PROBE_BSP.stat().st_size,
        "probe_bsp_sha256": sha(PROBE_BSP.read_bytes()),
        "probe_nav_bytes": len(nav_after),
        "probe_nav_sha256": sha(bytes(nav_after)),
        "entities_before": ents_before,
        "entities_after": ents_after,
        "logic_scripts": scripts,
        "nav_header_old_bsp_size": old_size,
        "nav_header_new_bsp_size": PROBE_BSP.stat().st_size,
        "nav_header_changed_offsets": changed,
        "src_pak": pak_before,
        "probe_pak": pak_after,
        "script_name": SCRIPT_NAME,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
