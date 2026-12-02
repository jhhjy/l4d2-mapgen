# -*- coding: utf-8 -*-
"""R269：临时 NAV 查询探针 BSP/NAV，不改正式地图。

从正式 maze_alone.bsp 复制一份，只在临时副本追加 logic_script 实体，
指向 r269_nav_query.nut；NAV 头同步到临时 BSP 的真实大小。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

from srctools.bsp import BSP
from srctools import Entity

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC_BSP = ROOT / "maps" / "maze_alone.bsp"
SRC_NAV = ROOT / "maps" / "maze_alone.nav"
OUT_BSP = ROOT / "maps" / "_r269_nav_query.bsp"
OUT_NAV = ROOT / "maps" / "_r269_nav_query.nav"
OUT_JSON = ROOT / "reports" / "r269_nav_query_probe.json"
SCRIPT_NAME = "r269_nav_query"


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    """生成临时探针 BSP/NAV，并验证正式 BSP 未被改动。"""
    src_hash = sha(SRC_BSP)
    OUT_BSP.unlink(missing_ok=True)
    OUT_NAV.unlink(missing_ok=True)
    shutil.copy2(SRC_BSP, OUT_BSP)
    bsp = BSP(OUT_BSP)
    before = list(bsp.ents.entities)
    if any(e["classname"] == "logic_script" for e in before):
        raise RuntimeError("正式 BSP 已有 logic_script，拒绝重复注入")

    probe_ent = Entity(bsp.ents, keys={
        "classname": "logic_script",
        "origin": "2142 2000 192",
        "vscripts": SCRIPT_NAME,
        "spawnflags": "0",
    })
    bsp.ents.add_ent(probe_ent)
    bsp.save()

    check = BSP(OUT_BSP)
    ents = list(check.ents.entities)
    scripts = [e.get("vscripts") for e in ents if e["classname"] == "logic_script"]
    if scripts != [SCRIPT_NAME]:
        raise RuntimeError(f"脚本实体注入失败：{scripts}")
    if sha(SRC_BSP) != src_hash:
        raise RuntimeError("正式 BSP 被意外修改")

    # ensure 新 BSP 的 DCT 仍在（bsp.save 会重写 PAK，必须显式核验）。
    names = check.pakfile.namelist() if check.pakfile else []
    if "stringtable_dictionary.dct" not in names:
        raise RuntimeError("探针 BSP 丢了 DCT")

    nav = bytearray(SRC_NAV.read_bytes())
    old_size = struct.unpack_from("<I", nav, 12)[0]
    struct.pack_into("<I", nav, 12, OUT_BSP.stat().st_size)
    OUT_NAV.write_bytes(nav)

    result = {
        "src_bsp_bytes": SRC_BSP.stat().st_size,
        "src_bsp_sha256": src_hash,
        "src_nav_bytes": SRC_NAV.stat().st_size,
        "src_nav_sha256": sha(SRC_NAV),
        "probe_bsp_bytes": OUT_BSP.stat().st_size,
        "probe_bsp_sha256": sha(OUT_BSP),
        "probe_nav_bytes": OUT_NAV.stat().st_size,
        "probe_nav_sha256": sha(OUT_NAV),
        "entities_before": len(before),
        "entities_after": len(ents),
        "logic_scripts": scripts,
        "pak_has_dct": True,
        "nav_old_bsp_size": old_size,
        "nav_new_bsp_size": OUT_BSP.stat().st_size,
    }
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

