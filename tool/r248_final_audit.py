# -*- coding: utf-8 -*-
"""R248 终审：island_c1 湿沙字符串替换、VPK、正式 smoke、相机取证与清理一致性。"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS
from srctools.vmf import VMF
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r248_island_c1_wetsand_20261201-104622")
VMF_PATH = ROOT / "maps" / "campaign" / "island_c1.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "island_c1.bsp"
PRE_BSP = BACKUP / "island_c1_pre.bsp"
PRE_VMF = BACKUP / "island_c1_pre.vmf"
PACK = ROOT / "maps" / "island_campaign.vpk"
PRE_PACK = BACKUP / "island_campaign_pre.vpk"
GAME_BSP = GAME / "maps" / "island_c1.bsp"
GAME_NAV = GAME / "maps" / "island_c1.nav"
GAME_PACK = GAME / "addons" / "island_campaign.vpk"
VMT = ROOT / "materials" / "coord2map" / "island_damp.vmt"
GAME_VMT = GAME / "materials" / "coord2map" / "island_damp.vmt"
SMOKE = ROOT / "reports" / "r248_island_c1_final_smoke.json"
CAM = ROOT / "reports" / "r248_island_c1_camera_capture.json"
CLEAN = ROOT / "reports" / "r248_island_c1_camera_cleanup.json"
PIXEL = ROOT / "reports" / "r248_island_c1_pixel_compare.json"
OUT = ROOT / "reports" / "r248_island_c1_final_audit.json"


def sha_bytes(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return sha_bytes(path.read_bytes())


def dump_lumps(path: Path) -> dict[str, str]:
    """返回 BSP 每个 lump 的数据哈希，用于确认只改字符串表。"""
    b = BSPFile(path)
    result = {}
    for name, lump in b.lumps.items():
        raw = lump.data
        result[str(name)] = "EMPTY" if raw is None else sha_bytes(raw)
    return result


def main() -> int:
    """执行全部检查。"""
    vmf_raw = VMF_PATH.read_bytes().decode("utf-8", errors="replace")
    vmf = VMF.parse(str(VMF_PATH))
    bsp = BSPFile(BSP_PATH)
    pre = BSPFile(PRE_BSP)
    str_data = bsp.get_lump(BSP_LUMPS.TEXDATA_STRING_DATA)
    old_str_data = pre.get_lump(BSP_LUMPS.TEXDATA_STRING_DATA)
    pre_lumps = dump_lumps(PRE_BSP)
    post_lumps = dump_lumps(BSP_PATH)
    changed_lumps = [k for k in pre_lumps if pre_lumps[k] != post_lumps.get(k)]

    pack = VPK(str(PACK))
    pre_pack = VPK(str(PRE_PACK))
    names = sorted(pack.filenames())
    pre_names = sorted(pre_pack.filenames())
    changed_entries = [
        n for n in names
        if sha_bytes(pack[n].read()) != sha_bytes(pre_pack[n].read())
    ]
    c1_in_pack = sha_bytes(pack["maps/island_c1.bsp"].read())
    vmt_in_pack = sha_bytes(pack["materials/coord2map/island_damp.vmt"].read())
    game_pack = sha(GAME_PACK)
    nav = GAME_NAV.read_bytes()
    nav_header = struct.unpack_from("<I", nav, 12)[0]
    smoke = json.loads(SMOKE.read_text(encoding="utf-8"))
    cam = json.loads(CAM.read_text(encoding="utf-8"))
    clean = json.loads(CLEAN.read_text(encoding="utf-8"))
    pixel = json.loads(PIXEL.read_text(encoding="utf-8"))

    checks = {
        "vmf_has_damp": "coord2map/island_damp" in vmf_raw,
        "vmf_sand_zero": "coord2map/island_sand" not in vmf_raw,
        "vmf_damp_5520": vmf_raw.count("coord2map/island_damp") == 5520,
        "vmf_parse": len(vmf.entities) >= 1100 and len(vmf.brushes) > 250,
        "bsp_damp_once": str_data.count(b"coord2map/island_damp\x00") == 1,
        "bsp_sand_zero": str_data.count(b"coord2map/island_sand\x00") == 0,
        "bsp_only_stringdata": changed_lumps == ["BSP_LUMPS.TEXDATA_STRING_DATA"],
        "bsp_source_game": sha(BSP_PATH) == sha(GAME_BSP),
        "pack_entries_191": len(names) == 191 and len(pre_names) == 191,
        "pack_only_c1_bsp": changed_entries == ["maps/island_c1.bsp"],
        "pack_c1_matches": c1_in_pack == sha(BSP_PATH),
        "pack_material_unchanged": vmt_in_pack == sha_bytes(pre_pack["materials/coord2map/island_damp.vmt"].read()),
        "pack_source_game": sha(PACK) == game_pack,
        "vmt_source_game": sha(VMT) == sha(GAME_VMT),
        "vmt_bytes": VMT.stat().st_size == 308,
        "nav_preserved": sha(GAME_NAV) == sha(BACKUP / "game_island_c1_pre.nav"),
        "nav_header_old": nav_header == 6071008,
        "smoke_pass": smoke["pass"],
        "camera_pass": cam["pass"],
        "camera_cleanup_pass": clean["pass"],
        "pixel_darker": (
            pixel["regions"]["bottom_land"]["after_mean_rgb"][0]
            < pixel["regions"]["bottom_land"]["before_mean_rgb"][0]
            and pixel["regions"]["left_ledge"]["after_mean_rgb"][0]
            < pixel["regions"]["left_ledge"]["before_mean_rgb"][0]
        ),
    }
    audit = {
        "round": "R248",
        "map": "island_c1",
        "vmf": {
            "bytes": VMF_PATH.stat().st_size,
            "sha256": sha(VMF_PATH),
            "damp_refs": vmf_raw.count("coord2map/island_damp"),
            "sand_refs": vmf_raw.count("coord2map/island_sand"),
            "entities": len(vmf.entities),
            "brushes": len(vmf.brushes),
        },
        "bsp": {
            "bytes": BSP_PATH.stat().st_size,
            "sha256": sha(BSP_PATH),
            "entities": len(bsp.ents.entities),
            "static_props": len(list(bsp.props)),
            "pak_entries": len(bsp.pakfile.namelist()) if bsp.pakfile else 0,
            "dct": [x for x in bsp.pakfile.namelist() if x.endswith(".dct")] if bsp.pakfile else [],
            "stringtable_damp": str_data.count(b"coord2map/island_damp\x00"),
            "stringtable_sand": str_data.count(b"coord2map/island_sand\x00"),
            "stringtable_bytes": len(str_data),
            "changed_lumps_vs_pre": changed_lumps,
            "pre_sha256": sha(PRE_BSP),
        },
        "pack": {
            "bytes": PACK.stat().st_size,
            "sha256": sha(PACK),
            "entries": len(names),
            "changed_entries": changed_entries,
            "c1_matches": c1_in_pack == sha(BSP_PATH),
            "game_sha256": game_pack,
        },
        "material": {
            "bytes": VMT.stat().st_size,
            "sha256": sha(VMT),
            "pack_sha256": vmt_in_pack,
            "source_game_match": sha(VMT) == sha(GAME_VMT),
        },
        "nav": {
            "bytes": GAME_NAV.stat().st_size,
            "sha256": sha(GAME_NAV),
            "header_bsp_size": nav_header,
            "current_bsp_size": BSP_PATH.stat().st_size,
            "pre_sha256": sha(BACKUP / "game_island_c1_pre.nav"),
            "unchanged": sha(GAME_NAV) == sha(BACKUP / "game_island_c1_pre.nav"),
        },
        "smoke": smoke,
        "camera": cam,
        "camera_cleanup": clean,
        "pixel_compare": pixel,
        "checks": checks,
        "pass": all(checks.values()),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
