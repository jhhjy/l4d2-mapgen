# -*- coding: utf-8 -*-
"""R248：island_c1 湿沙切换前只读基线。

只读取 VMF/BSP/VPK/NAV，不改任何文件。输出 JSON，供改动前后对照。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
MAP = "island_c1"
VMF = MAPS / "campaign" / f"{MAP}.vmf"
BSP = MAPS / "campaign" / f"{MAP}.bsp"
PACK = MAPS / "island_campaign.vpk"
GAME_BSP = GAME / "maps" / f"{MAP}.bsp"
GAME_NAV = GAME / "maps" / f"{MAP}.nav"
OUT = ROOT / "reports" / "r248_island_c1_probe.json"
LH = 12
LUMPS = 64


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """采集只读基线。"""
    vmf = VMF.read_bytes()
    bsp = BSP.read_bytes()
    hdr = [struct.unpack_from("<iiii", bsp, LH + i * 16) for i in range(LUMPS)]
    idx = BSP_LUMPS.TEXDATA_STRING_DATA.value
    off, length = hdr[idx][0], hdr[idx][1]
    string_blob = bsp[off:off + length]
    sand_count = string_blob.count(b"coord2map/island_sand\x00")
    damp_count = string_blob.count(b"coord2map/island_damp\x00")
    strings = [x.decode("utf-8", "replace") for x in string_blob.split(b"\x00") if x]
    b = BSPFile(str(BSP))
    ents = list(b.ents.entities)
    statics = [e for e in ents if e.get("classname") == "prop_static"]
    pak_names = b.pakfile.namelist() if b.pakfile else []
    pack = VPK(str(PACK))
    pack_names = sorted(pack.filenames())
    pack_bsp = pack[f"maps/{MAP}.bsp"].read()
    pack_vmt = pack["materials/coord2map/island_damp.vmt"].read()
    game_nav = GAME_NAV.read_bytes()

    out = {
        "round": "R248",
        "map": MAP,
        "audit_only": True,
        "vmf": {
            "bytes": len(vmf),
            "sha256": sha(vmf),
            "island_sand_refs": vmf.count(b"coord2map/island_sand"),
            "island_damp_refs": vmf.count(b"coord2map/island_damp"),
            "island_sand_n_refs": vmf.count(b"island_sand_n"),
        },
        "bsp": {
            "bytes": len(bsp),
            "sha256": sha(bsp),
            "entities": len(ents),
            "prop_static": len(statics),
            "pak_entries": len(pak_names),
            "dct": [x for x in pak_names if x.endswith(".dct")],
            "stringtable_index": idx,
            "stringtable_bytes": length,
            "stringtable_sand": sand_count,
            "stringtable_damp": damp_count,
            "stringtable_strings_sample": strings[:20],
        },
        "pack": {
            "bytes": PACK.stat().st_size,
            "sha256": sha(PACK.read_bytes()),
            "entries": len(pack_names),
            "has_map_bsp": f"maps/{MAP}.bsp" in pack_names,
            "map_bsp_bytes": len(pack_bsp),
            "map_bsp_sha256": sha(pack_bsp),
            "has_damp_vmt": "materials/coord2map/island_damp.vmt" in pack_names,
            "damp_vmt_bytes": len(pack_vmt),
            "damp_vmt_sha256": sha(pack_vmt),
        },
        "game": {
            "bsp_bytes": GAME_BSP.stat().st_size,
            "bsp_sha256": sha(GAME_BSP.read_bytes()),
            "nav_bytes": len(game_nav),
            "nav_sha256": sha(game_nav),
            "source_game_bsp_match": sha(GAME_BSP.read_bytes()) == sha(bsp),
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
