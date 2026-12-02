# -*- coding: utf-8 -*-
"""R265：把改前正式 BSP 的 DCT 与自定义 VMT 补进新编译 BSP。

本轮只抬升屋顶空调 origin z=400 -> 440.25，几何/实体数量不变；
vbsp 仍只产出 cubemap，需要从改前正式 BSP 补回
stringtable_dictionary.dct 与 materials/coord2map/city_asphalt_c3.vmt。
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
NEW_BSP = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
OLD_BSP = Path(r"D:\L4D2_Work\r265_skyscraper_c2_ac_20261202-032825\maps__campaign__skyscraper_c2.bsp")
OUT = ROOT / "reports" / "r265_pak_dct.json"
HEADER = 12
PAK_INDEX = 40


def sha(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def read_pak(raw: bytes):
    """读取 BSP PAKFILE 的 off/length 和 zip。"""
    off, length, ver, four = struct.unpack_from("<iiii", raw, HEADER + PAK_INDEX * 16)
    data = raw[off:off + length]
    return off, length, data, zipfile.ZipFile(io.BytesIO(data))


def main() -> int:
    """补回 DCT/VMT 并写审计。"""
    old_raw = OLD_BSP.read_bytes()
    new_raw = NEW_BSP.read_bytes()
    _, _, old_pak, old_zip = read_pak(old_raw)
    _, _, new_pak, new_zip = read_pak(new_raw)
    old_names = old_zip.namelist()
    new_names = new_zip.namelist()
    for required in ("stringtable_dictionary.dct", "materials/coord2map/city_asphalt_c3.vmt"):
        if required not in old_names:
            raise RuntimeError(f"改前 BSP 缺 {required}")

    already = ("stringtable_dictionary.dct" in new_names
               and "materials/coord2map/city_asphalt_c3.vmt" in new_names)
    if already:
        final = new_raw
        new_off = read_pak(new_raw)[0]
        added = []
    else:
        items = [(name, new_zip.read(name)) for name in new_names]
        added = []
        for name in old_names:
            if name in new_names:
                continue
            items.append((name, old_zip.read(name)))
            added.append(name)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as archive:
            for name, data in items:
                archive.writestr(name, data)
        pak = buf.getvalue()
        out = bytearray(new_raw)
        out.extend(pak)
        new_off = len(new_raw)
        base = HEADER + PAK_INDEX * 16
        struct.pack_into("<i", out, base + 0, new_off)
        struct.pack_into("<i", out, base + 4, len(pak))
        struct.pack_into("<i", out, base + 8, 0)
        struct.pack_into("<i", out, base + 12, 0)
        final = bytes(out)
        NEW_BSP.write_bytes(final)

    check = BSP(str(NEW_BSP))
    if len(check.ents.entities) != 1155 or len(check.props) != 668:
        raise RuntimeError(
            f"最终 BSP 实体/静态道具数量变化（R265 只抬空调，预期 1155/668）: "
            f"{len(check.ents.entities)}/{len(check.props)}"
        )
    _, _, final_pak, final_zip = read_pak(final)
    final_names = final_zip.namelist()
    if "stringtable_dictionary.dct" not in final_names:
        raise RuntimeError("最终 PAK 缺 DCT")
    if "materials/coord2map/city_asphalt_c3.vmt" not in final_names:
        raise RuntimeError("最终 PAK 缺 VMT")

    dct = final_zip.read("stringtable_dictionary.dct")
    vmt = final_zip.read("materials/coord2map/city_asphalt_c3.vmt")
    audit = {
        "round": "R265",
        "map": "skyscraper_c2",
        "old_bsp_bytes": len(old_raw),
        "new_bsp_before_pak_bytes": new_off,
        "final_bsp_bytes": len(final),
        "final_bsp_sha256": sha(final),
        "entities": len(check.ents.entities),
        "static_props": len(check.props),
        "dynamic_props": sum(1 for e in check.ents.entities if str(e.get("classname", "")).startswith("prop_dynamic")),
        "already_packaged": already,
        "pak": {
            "offset": new_off,
            "bytes": len(final_pak),
            "entries": final_names,
            "added_from_old": added,
            "dct_bytes": len(dct),
            "dct_sha256": sha(dct),
            "dct_paths_bsp": dct.count(b"maps/skyscraper_c2.bsp"),
            "dct_paths_nav": dct.count(b"maps/skyscraper_c2.nav"),
            "vmt_bytes": len(vmt),
            "vmt_sha256": sha(vmt),
            "test_residue": any(x in dct for x in (b"r259", b"_r259", b"_r257", b"_r260", b"test_dct")),
        },
        "old_pak_entries": old_names,
        "new_pak_before_entries": new_names,
    }
    if audit["pak"]["dct_paths_bsp"] < 1 or audit["pak"]["dct_paths_nav"] < 1:
        raise RuntimeError(f"DCT 路径异常: {audit['pak']}")
    if audit["pak"]["test_residue"]:
        raise RuntimeError("DCT 含测试残留")
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
