# -*- coding: utf-8 -*-
"""R249 maze_c2 U 型高台最终审计。

覆盖：源文件一致性、BSP 实体/静态道具/PAK/DCT、游戏安装、NAV、
VPK、正式 smoke、同机位 before/after、对照图、俯视覆盖图、相机清理。
NAV 头部 bsp_size 只作为已知风险记录，不冒充本轮已重建。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from PIL import Image
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
CAMP_BSP = ROOT / "maps" / "campaign" / "maze_c2.bsp"
CAMP_VMF = ROOT / "maps" / "campaign" / "maze_c2.vmf"
ROOT_BSP = ROOT / "maps" / "maze_c2.bsp"
ROOT_VMF = ROOT / "maps" / "maze_c2.vmf"
GAME_BSP = GAME / "maps" / "maze_c2.bsp"
GAME_NAV = GAME / "maps" / "maze_c2.nav"
NEW_VPK = ROOT / "maps" / "maze_campaign.vpk"
OUT = ROOT / "reports" / "r249_maze_c2_final_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def load_json(path: Path):
    """读取 JSON。"""
    return json.loads(path.read_text(encoding="utf-8"))


def size_ok(path: Path, expected: tuple[int, int]) -> bool:
    """检查 PNG 尺寸。"""
    if not path.exists():
        return False
    return Image.open(path).size == expected


def main() -> int:
    """执行 21 项检查。"""
    bsp = BSP(str(GAME_BSP))
    ent_text = bsp.get_lump(BSP_LUMPS.ENTITIES).decode("utf-8", errors="replace")
    pak_names = bsp.pakfile.namelist() if bsp.pakfile else []
    pak_off, pak_len, pak_ver, pak_four = struct.unpack_from("<iiii", GAME_BSP.read_bytes(), 12 + 40 * 16)
    dct = bsp.pakfile.read("stringtable_dictionary.dct") if "stringtable_dictionary.dct" in pak_names else b""
    nav = GAME_NAV.read_bytes()
    nav_header = struct.unpack_from("<I", nav, 12)[0]
    smoke = load_json(ROOT / "reports" / "r249_maze_c2_final_smoke.json")
    cam_before = load_json(ROOT / "reports" / "r249_maze_c2_camera_capture_before.json")
    cam_after = load_json(ROOT / "reports" / "r249_maze_c2_camera_capture_after.json")
    vpk = load_json(ROOT / "reports" / "r249_maze_c2_vpk_audit.json")

    checks = [
        ("campaign_bsp", CAMP_BSP.stat().st_size == 14288433
         and sha(CAMP_BSP) == "10AD74DD9EB72188FBB6597EDF5186A9082FE189E6561D578214714301AAD7F9"),
        ("campaign_vmf", CAMP_VMF.stat().st_size == 1831114
         and sha(CAMP_VMF) == "2B4F599C3A432D3CFC2E230405F45D5F72F8F7AB4A22CEF116724983F958C60A"),
        ("root_vmf_synced", ROOT_VMF.read_bytes() == CAMP_VMF.read_bytes()),
        ("root_bsp_synced", ROOT_BSP.read_bytes() == CAMP_BSP.read_bytes()),
        ("game_bsp_matches", GAME_BSP.read_bytes() == CAMP_BSP.read_bytes()),
        ("entities_638", len(bsp.ents.entities) == 638),
        ("static_props_243", len(bsp.props) == 243),
        ("pak_entries_3", pak_names == [
            "materials/maps/maze_c2/cubemapdefault.vtf",
            "materials/maps/maze_c2/cubemapdefault.hdr.vtf",
            "stringtable_dictionary.dct",
        ]),
        ("dct_hash", len(dct) == 1492171
         and hashlib.sha256(dct).hexdigest().upper() == "B8999EE00F4A510639AC44DD7C796DF73E17E0854233C533B11ABD3C4A0B0ACE"),
        ("dct_bsp_path", dct.count(b"maps/maze_c2.bsp") >= 1),
        ("dct_nav_path", dct.count(b"maps/maze_c2.nav") >= 1),
        ("no_camera_entity", "r249_camera" not in ent_text),
        ("nav_unchanged", len(nav) == 18910
         and sha(GAME_NAV) == "2E3B9BBA8935A817415C28372C52B10775A3374A375D645A2E672BFFB1EE3F51"),
        ("vpk_audit_pass", vpk["pass"] is True),
        ("vpk_c2_matches", vpk["c2_bsp"]["matches_final"] is True),
        ("smoke_pass", smoke["pass"] is True and size_ok(ROOT / "reports" / "r249_maze_c2_default.png", (1280, 720))),
        ("camera_before", cam_before["pass"] is True and size_ok(ROOT / "reports" / "r249_maze_c2_uturn_before.png", (1280, 720))),
        ("camera_after", cam_after["pass"] is True and size_ok(ROOT / "reports" / "r249_maze_c2_uturn_after.png", (1280, 720))),
        ("compare_image", size_ok(ROOT / "reports" / "r249_maze_c2_uturn_compare.png", (1280, 1544))),
        ("topdown_uturn", size_ok(ROOT / "reports" / "r249_maze_c2_uturn_topdown.png", (1116, 1227))),
        ("no_camera_residue", not (GAME / "scripts" / "vscripts" / "r249_camera.nut").exists()
         and not list((GAME / "maps").glob("*r249*"))),
    ]
    audit = {
        "round": "R249",
        "map": "maze_c2",
        "checks": [{"name": n, "pass": bool(p)} for n, p in checks],
        "passed": sum(1 for _, p in checks if p),
        "total": len(checks),
        "pass": all(p for _, p in checks),
        "bsp": {
            "bytes": GAME_BSP.stat().st_size,
            "sha256": sha(GAME_BSP),
            "entities": len(bsp.ents.entities),
            "static_props": len(bsp.props),
            "pak_offset": pak_off,
            "pak_bytes": pak_len,
            "pak_version": pak_ver,
            "pak_four": pak_four,
            "pak_entries": pak_names,
            "dct_bytes": len(dct),
            "dct_sha256": hashlib.sha256(dct).hexdigest().upper(),
        },
        "nav": {
            "bytes": len(nav),
            "sha256": sha(GAME_NAV),
            "header_bsp_size": nav_header,
            "header_matches_final_bsp": nav_header == GAME_BSP.stat().st_size,
            "note": "NAV 未重建；头部 bsp_size 与 14,288,433 B 新 BSP 不一致。",
        },
        "vpk": {
            "bytes": NEW_VPK.stat().st_size,
            "sha256": sha(NEW_VPK),
            "audit": str(ROOT / "reports" / "r249_maze_c2_vpk_audit.json"),
        },
        "evidence": {
            "default": str(ROOT / "reports" / "r249_maze_c2_default.png"),
            "before": str(ROOT / "reports" / "r249_maze_c2_uturn_before.png"),
            "after": str(ROOT / "reports" / "r249_maze_c2_uturn_after.png"),
            "compare": str(ROOT / "reports" / "r249_maze_c2_uturn_compare.png"),
            "topdown": str(ROOT / "reports" / "r249_maze_c2_uturn_topdown.png"),
        },
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
