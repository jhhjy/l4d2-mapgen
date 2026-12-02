# -*- coding: utf-8 -*-
"""R251：把旧 skyscraper_c2 BSP 的 DCT 与自定义 VMT 补进新编译 BSP。

新 BSP 只自动生成两张 cubemap，丢失了旧 PAK 中的
`materials/coord2map/city_asphalt_c3.vmt` 和
`stringtable_dictionary.dct`。这里保留新 cubemap，按旧 PAK 顺序补回缺失项，
只改 PAKFILE 一个 lump 的 offset/length，其余 lump 原样保留。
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
BACKUP = Path(r"D:\L4D2_Work\r251_skyscraper_c2_roofdeck_20261201-131044")
OLD_BSP = BACKUP / "game_skyscraper_c2_pre.bsp"
OUT = ROOT / "reports" / "r251_skyscraper_c2_pak_dct.json"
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
    """补回旧 PAK 缺失项并写审计。"""
    old_raw = OLD_BSP.read_bytes()
    new_raw = NEW_BSP.read_bytes()
    _, _, old_pak, old_zip = read_pak(old_raw)
    _, _, new_pak, new_zip = read_pak(new_raw)
    old_names = old_zip.namelist()
    new_names = new_zip.namelist()
    if "stringtable_dictionary.dct" not in old_names:
        raise RuntimeError("旧 BSP 缺 DCT")
    if "materials/coord2map/city_asphalt_c3.vmt" not in old_names:
        raise RuntimeError("旧 BSP 缺 city_asphalt_c3.vmt")

    # 重跑保护：如果上一次已经成功写入 PAK，则只校验，不重复追加。
    already = ("stringtable_dictionary.dct" in new_names
               and "materials/coord2map/city_asphalt_c3.vmt" in new_names)
    if already:
        final = new_raw
        final_zip = new_zip
        new_off, new_pak = read_pak(new_raw)[0], read_pak(new_raw)[2]
        added = []
    else:
        # 新 PAK 条目先保留；再按旧 PAK 顺序补回新包没有的条目。
        items = [(n, new_zip.read(n)) for n in new_names]
        added = []
        for name in old_names:
            if name in new_names:
                continue
            items.append((name, old_zip.read(name)))
            added.append(name)

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
            for name, data in items:
                z.writestr(name, data)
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
        final_zip = zipfile.ZipFile(io.BytesIO(pak))
        new_pak = pak

    check = BSP(str(NEW_BSP))
    if len(check.ents.entities) != 1153 or len(check.props) != 668:
        raise RuntimeError(f"最终 BSP 实体/静态道具数量变化: {len(check.ents.entities)}/{len(check.props)}")
    _, _, final_pak, final_zip = read_pak(final)
    final_names = final_zip.namelist()
    if "stringtable_dictionary.dct" not in final_names:
        raise RuntimeError("最终 PAK 缺 DCT")
    if "materials/coord2map/city_asphalt_c3.vmt" not in final_names:
        raise RuntimeError("最终 PAK 缺 city_asphalt_c3.vmt")

    dct = final_zip.read("stringtable_dictionary.dct")
    vmt = final_zip.read("materials/coord2map/city_asphalt_c3.vmt")
    audit = {
        "round": "R251",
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
            "test_residue": any(x in dct for x in (b"r251", b"_r251", b"test_dct")),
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
