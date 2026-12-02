# -*- coding: utf-8 -*-
"""R257：给踏步探针 BSP 补 DCT + logic_script，准备 nav_generate 测试。"""
from __future__ import annotations

import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path

from srctools import Entity
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PROBE = ROOT / "maps" / "campaign" / "_r257_worlddeck_probe.bsp"
FORMAL = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
OUT_JSON = ROOT / "reports" / "r257_worlddeck_probe_bsp.json"
HEADER = 12
PAK_INDEX = 40
DCT_NAME = "stringtable_dictionary.dct"
SCRIPT = "r257_bot_probe"


def sha(p: Path) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def pak_info(raw: bytes):
    """读 PAK 头。"""
    off, length, ver, four = struct.unpack_from("<iiii", raw, HEADER + PAK_INDEX * 16)
    return off, length, ver, four, raw[off:off + length]


def main() -> int:
    """注入脚本实体并追加正式 DCT；只改探针 BSP。"""
    formal = FORMAL.read_bytes()
    _, _, _, _, pak = pak_info(formal)
    z = zipfile.ZipFile(io.BytesIO(pak))
    if DCT_NAME not in z.namelist():
        raise RuntimeError("正式 BSP 缺 DCT")
    dct = z.read(DCT_NAME)

    bsp = BSP(PROBE)
    ents_before = list(bsp.ents.entities)
    if any(e.get("vscripts") == SCRIPT for e in ents_before):
        raise RuntimeError("探针 BSP 已有同名脚本")
    bsp.ents.add_ent(Entity(bsp.ents, keys={
        "classname": "logic_script",
        "origin": "-3095 -320 400",
        "vscripts": SCRIPT,
        "spawnflags": "0",
    }))
    bsp.save()

    raw = PROBE.read_bytes()
    _, _, _, _, probe_pak = pak_info(raw)
    items = []
    if probe_pak:
        try:
            pz = zipfile.ZipFile(io.BytesIO(probe_pak))
            items = [(n, pz.read(n)) for n in pz.namelist() if n != DCT_NAME]
        except Exception:
            items = []
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as outz:
        for name, data in items:
            outz.writestr(name, data)
        outz.writestr(DCT_NAME, dct)
    newpak = buf.getvalue()

    final = bytearray(raw)
    new_off = len(final)
    final.extend(newpak)
    base = HEADER + PAK_INDEX * 16
    struct.pack_into("<i", final, base + 0, new_off)
    struct.pack_into("<i", final, base + 4, len(newpak))
    struct.pack_into("<i", final, base + 8, 0)
    struct.pack_into("<i", final, base + 12, 0)
    PROBE.write_bytes(final)

    check = BSP(PROBE)
    ents = list(check.ents.entities)
    scripts = [e.get("vscripts") for e in ents if e["classname"] == "logic_script"]
    _, _, _, _, final_pak = pak_info(final)
    fz = zipfile.ZipFile(io.BytesIO(final_pak))
    audit = {
        "probe_bsp_bytes": len(final),
        "probe_bsp_sha256": sha(PROBE),
        "entities_before": len(ents_before),
        "entities_after": len(ents),
        "logic_scripts": scripts,
        "dct_bytes": len(dct),
        "dct_sha256": sha(Path(FORMAL)) if False else hashlib.sha256(dct).hexdigest().upper(),
        "dct_paths_skyscraper_bsp": dct.count(b"maps/skyscraper_c2.bsp"),
        "dct_paths_skyscraper_nav": dct.count(b"maps/skyscraper_c2.nav"),
        "pak_entries": fz.namelist(),
        "probe_path": str(PROBE),
    }
    OUT_JSON.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


