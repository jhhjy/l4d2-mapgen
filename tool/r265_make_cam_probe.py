# -*- coding: utf-8 -*-
"""R265：生成改前/改后两张相机探针 BSP。

从两个 BSP 各复制一份，追加 logic_script(r265_cam)，并把正式 NAV
头部对齐到探针 BSP 长度；不改正式 VMF/BSP/NAV。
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
OLD_BSP = Path(r"D:\L4D2_Work\r265_skyscraper_c2_ac_20261202-032825\maps__campaign__skyscraper_c2.bsp")
NEW_BSP = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
FORMAL_NAV = ROOT / "maps" / "campaign" / "skyscraper_c2.nav"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT_JSON = ROOT / "reports" / "r265_cam_probe.json"
HEADER = 12
PAK_INDEX = 40
DCT = "stringtable_dictionary.dct"
SCRIPT = "r265_cam"


def sha(path: Path) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def pak_entries(raw: bytes) -> list[str]:
    """读取 BSP PAK 条目名。"""
    off, length, _, _ = struct.unpack_from("<iiii", raw, HEADER + PAK_INDEX * 16)
    try:
        return zipfile.ZipFile(io.BytesIO(raw[off:off + length])).namelist()
    except Exception:
        return []


def make_one(tag: str, src: Path, out: Path) -> dict:
    """复制 BSP 并注入相机脚本，生成对齐 NAV。"""
    if out.exists():
        out.unlink()
    shutil.copy2(src, out)
    bsp = BSP(out)
    before = len(bsp.ents.entities)
    ent = Entity(bsp.ents, keys={
        "classname": "logic_script",
        "origin": "-3117 -320 430",
        "vscripts": SCRIPT,
        "spawnflags": "0",
    })
    bsp.ents.add_ent(ent)
    bsp.save()
    check = BSP(out)
    after = len(check.ents.entities)
    if after != before + 1:
        raise RuntimeError(f"{tag} 实体数量异常 {before}->{after}")
    if DCT not in pak_entries(out.read_bytes()):
        raise RuntimeError(f"{tag} 探针 BSP 丢 DCT")
    nav = bytearray(FORMAL_NAV.read_bytes())
    struct.pack_into("<I", nav, 12, out.stat().st_size)
    nav_path = out.with_suffix(".nav")
    nav_path.write_bytes(nav)
    return {
        "tag": tag,
        "src_bytes": src.stat().st_size,
        "src_sha256": sha(src),
        "probe_bytes": out.stat().st_size,
        "probe_sha256": sha(out),
        "probe_nav_bytes": nav_path.stat().st_size,
        "probe_nav_sha256": sha(nav_path),
        "nav_header": struct.unpack_from("<I", nav, 12)[0],
        "entities_before": before,
        "entities_after": after,
    }


def main() -> int:
    """生成 before/after 两张探针并安装相机脚本。"""
    out_before = ROOT / "maps" / "_r265_cam_before.bsp"
    out_after = ROOT / "maps" / "_r265_cam_after.bsp"
    before = make_one("before", OLD_BSP, out_before)
    after = make_one("after", NEW_BSP, out_after)
    dst_script = GAME / "scripts" / "vscripts" / "r265_cam.nut"
    shutil.copy2(ROOT / "tool" / "r265_cam.nut", dst_script)
    result = {
        "round": "R265",
        "script": str(dst_script),
        "script_sha256": sha(dst_script),
        "before": before,
        "after": after,
    }
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
